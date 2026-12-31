"""Background worker loop that runs queued jobs such as document ingestion."""

import logging
import time

from dotenv import load_dotenv

from app.config import load_settings
from app.ingest import ingest_document
from app.jobs import Job, JobQueue
from app.observability import setup_logging
from app.services import Services, build_services

log = logging.getLogger("policydesk.worker")


def handle(services: Services, job: Job) -> None:
    """Dispatch a claimed job by kind."""
    if job.kind == "ingest":
        payload = job.payload
        ingest_document(
            services.db,
            services.embedder,
            job.tenant_id,
            "worker",
            str(payload["id"]),
            str(payload["title"]),
            str(payload["department"]),
            str(payload["body"]),
            services.clock(),
        )
        return
    raise ValueError(f"Unknown job kind: {job.kind}")


def run_once(services: Services, queue: JobQueue) -> bool:
    """Claim and run at most one ready job; return True if a job was processed."""
    job = queue.claim()
    if job is None:
        return False
    try:
        handle(services, job)
    except Exception as error:
        status = queue.fail(job.id, type(error).__name__)
        log.warning("job failed", extra={"fields": {"job": job.id, "status": status}})
        return True
    queue.complete(job.id)
    log.info("job done", extra={"fields": {"job": job.id}})
    return True


def main() -> None:
    """Poll the SQLite job queue continuously."""
    load_dotenv()
    setup_logging()
    services = build_services(load_settings())
    queue = JobQueue(services.db, services.clock)
    try:
        while True:
            if not run_once(services, queue):
                time.sleep(2)
    except KeyboardInterrupt:
        log.info("worker stopped")


if __name__ == "__main__":
    main()
