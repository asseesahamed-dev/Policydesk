"""Structured JSON logging with request_id context and Prometheus-style metrics."""

import contextvars
import json
import logging
import sys
import threading
import time
from collections import defaultdict, deque

from app.evaluation import percentile

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")
BUCKETS = (0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0)


class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON with request_id and safe fields."""

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": round(time.time(), 3),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get(),
        }
        entry.update(getattr(record, "fields", {}))
        if record.exc_info:
            entry["error_type"] = record.exc_info[0].__name__ if record.exc_info[0] else ""
        return json.dumps(entry)


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Configure and return the policydesk JSON logger."""
    logger = logging.getLogger("policydesk")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.propagate = False
    logger.setLevel(level)
    return logger


class Metrics:
    """Thread-safe counters and latency histogram rendered in Prometheus text format."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.counters: dict[tuple[str, tuple[tuple[str, str], ...]], float] = defaultdict(float)
        self.buckets = [0] * len(BUCKETS)
        self.count = 0
        self.total = 0.0
        self.recent: deque[float] = deque(maxlen=1000)

    def inc(self, name: str, amount: float = 1, **labels: str) -> None:
        """Increment a labeled counter safely across threads."""
        with self._lock:
            self.counters[(name, tuple(sorted(labels.items())))] += amount

    def observe(self, seconds: float) -> None:
        """Record a request duration sample into histogram buckets and recent window."""
        with self._lock:
            self.count += 1
            self.total += seconds
            self.recent.append(seconds)
            for idx, limit in enumerate(BUCKETS):
                if seconds <= limit:
                    self.buckets[idx] += 1

    def p95_ms(self) -> float:
        """Return 95th percentile recent latency in milliseconds."""
        with self._lock:
            return percentile(list(self.recent), 95) * 1000

    def render(self) -> str:
        """Render counters and histogram in Prometheus exposition text format."""
        with self._lock:
            lines = []
            for (name, labels), value in sorted(self.counters.items()):
                text = ",".join(f'{k}="{v}"' for k, v in labels)
                lines.append(f"{name}{{{text}}} {value:g}" if text else f"{name} {value:g}")
            for limit, count in zip(BUCKETS, self.buckets, strict=True):
                lines.append(f'http_request_duration_seconds_bucket{{le="{limit}"}} {count}')
            lines.append(f'http_request_duration_seconds_bucket{{le="+Inf"}} {self.count}')
            lines.append(f"http_request_duration_seconds_sum {self.total:.6f}")
            lines.append(f"http_request_duration_seconds_count {self.count}")
            return "\n".join(lines) + "\n"
