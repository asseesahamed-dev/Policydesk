"""Durable SQLite-backed job queue with deduplication, stale recovery, and backoff."""

import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.db import Database

STALE_SECONDS = 300


@dataclass(frozen=True)
class Job:
    id: int
    tenant_id: str
    kind: str
    payload: dict[str, Any]
    attempts: int


class JobQueue:
    """Enqueue, claim, complete, and retry background jobs using SQLite transactions."""

    def __init__(self, db: Database, clock: Callable[[], float] = time.time) -> None:
        self.db = db
        self.clock = clock

    def enqueue(self, tenant_id: str, kind: str, payload: dict[str, Any]) -> tuple[int, bool]:
        """Queue a job once per (tenant_id, dedupe_key), returning (job_id, created)."""
        dedupe_key = hashlib.sha256(
            json.dumps([kind, payload], sort_keys=True).encode()
        ).hexdigest()
        with self.db.session(write=True) as conn:
            inserted = conn.execute(
                "INSERT INTO jobs (tenant_id, kind, payload, dedupe_key) "
                "VALUES (?, ?, ?, ?) ON CONFLICT (tenant_id, dedupe_key) DO NOTHING",
                (tenant_id, kind, json.dumps(payload), dedupe_key),
            ).rowcount
            conn.execute(
                "UPDATE jobs SET status = 'queued', attempts = 0, run_after = 0 "
                "WHERE tenant_id = ? AND dedupe_key = ? AND status IN ('done', 'dead')",
                (tenant_id, dedupe_key),
            )
            row = conn.execute(
                "SELECT id FROM jobs WHERE tenant_id = ? AND dedupe_key = ?",
                (tenant_id, dedupe_key),
            ).fetchone()
        return int(row["id"]), bool(inserted)

    def claim(self) -> Job | None:
        """Recover stale running jobs and atomically claim the next ready job."""
        now = self.clock()
        with self.db.session(write=True) as conn:
            conn.execute(
                "UPDATE jobs SET status = CASE WHEN attempts >= max_attempts THEN 'dead' "
                "ELSE 'queued' END WHERE status = 'running' AND locked_at < ?",
                (now - STALE_SECONDS,),
            )
            row = conn.execute(
                "SELECT * FROM jobs WHERE status = 'queued' AND run_after <= ? "
                "ORDER BY id LIMIT 1",
                (now,),
            ).fetchone()
            if row is None:
                return None
            conn.execute(
                "UPDATE jobs SET status = 'running', attempts = attempts + 1, locked_at = ? "
                "WHERE id = ?",
                (now, row["id"]),
            )
        return Job(
            row["id"],
            row["tenant_id"],
            row["kind"],
            json.loads(row["payload"]),
            row["attempts"] + 1,
        )

    def complete(self, job_id: int) -> None:
        """Mark a running job as completed."""
        with self.db.session(write=True) as conn:
            conn.execute(
                "UPDATE jobs SET status = 'done', last_error = '' WHERE id = ?", (job_id,)
            )

    def fail(self, job_id: int, error: str) -> str:
        """Schedule a retry with exponential backoff, or mark dead after max_attempts."""
        with self.db.session(write=True) as conn:
            row = conn.execute(
                "SELECT attempts, max_attempts FROM jobs WHERE id = ?", (job_id,)
            ).fetchone()
            if row["attempts"] >= row["max_attempts"]:
                status = "dead"
                run_after = 0.0
            else:
                status = "queued"
                run_after = self.clock() + float(2 ** row["attempts"])
            conn.execute(
                "UPDATE jobs SET status = ?, run_after = ?, last_error = ? WHERE id = ?",
                (status, run_after, error[:200], job_id),
            )
        return status
