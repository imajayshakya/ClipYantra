"""Run one dispatch batch independently of a Celery worker or beat scheduler."""

import argparse
from collections.abc import Callable

from celery import Celery

from app.core.config import get_settings
from app.db.session import get_sync_session_factory
from app.services.outbox_dispatcher import OutboxDispatcher


def celery_sender(client: Celery) -> Callable[[str, str, str], None]:
    def send(job_kind: str, job_id: str, event_id: str) -> None:
        task_names = {
            "scene_detection": "clipyantra.jobs.scene_detection.v1",
            "candidate_analysis": "clipyantra.jobs.candidate_analysis.v1",
        }
        if job_kind not in task_names:
            raise ValueError("unsupported job kind")
        # This versioned envelope carries a job ID, not a media asset ID.
        client.send_task(
            task_names[job_kind],
            kwargs={"job_id": job_id, "event_id": event_id, "version": 1},
            task_id=job_id,
            queue="clipyantra.processing.v1",
            retry=False,
            ignore_result=True,
        )

    return send


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=100, choices=range(1, 1001), metavar="1..1000")
    args = parser.parse_args()
    settings = get_settings()
    if settings.database_url is None:
        parser.error("a migrated DATABASE_URL is required")
    with Celery("job-dispatch", broker=settings.CELERY_BROKER_URL) as client:
        client.conf.update(
            broker_connection_timeout=5,
            broker_transport_options={"socket_timeout": 5, "socket_connect_timeout": 5},
        )
        dispatcher = OutboxDispatcher(get_sync_session_factory(), celery_sender(client))
        print(f"dispatch attempts: {dispatcher.run_batch(args.limit)}")


if __name__ == "__main__":
    main()
