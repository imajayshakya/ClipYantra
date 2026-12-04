"""Publish a bounded batch of durable intents; delivery is at least once."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session, sessionmaker

from app.db.job_repository import SUPPORTED_JOB_KINDS
from app.db.models import OutboxEvent, ProcessingJob, new_uuid, utc_now


@dataclass(frozen=True)
class Claim:
    event_id: str
    job_id: str
    job_kind: str
    token: str
    attempt: int


class OutboxDispatcher:
    def __init__(
        self,
        sessions: sessionmaker[Session],
        send: Callable[[str, str, str], None],
        *,
        clock: Callable[[], datetime] | None = None,
        max_attempts: int = 3,
        lease_seconds: int = 30,
    ) -> None:
        if min(max_attempts, lease_seconds) < 1:
            raise ValueError("positive attempts and lease required")
        self.sessions = sessions
        self.send = send
        self.clock = clock
        self.max_attempts = max_attempts
        self.lease = timedelta(seconds=lease_seconds)

    def _now(self, db: Session) -> datetime:
        if self.clock is not None:
            return self.clock()
        if db.get_bind().dialect.name == "postgresql":
            return db.execute(select(func.now())).scalar_one()
        return utc_now()

    def _claim(self) -> Claim | None:
        with self.sessions.begin() as db:
            now = self._now(db)
            row = db.execute(
                select(OutboxEvent, ProcessingJob.job_kind)
                .join(ProcessingJob, ProcessingJob.id == OutboxEvent.aggregate_id)
                .where(
                    OutboxEvent.event_type == "job.dispatch",
                    OutboxEvent.aggregate_type == "processing_job",
                    ProcessingJob.job_kind.in_(SUPPORTED_JOB_KINDS),
                    or_(
                        and_(
                            OutboxEvent.status.in_(("pending", "failed")),
                            OutboxEvent.next_attempt_at <= now,
                        ),
                        and_(OutboxEvent.status == "claimed", OutboxEvent.lease_until <= now),
                    ),
                )
                .order_by(OutboxEvent.next_attempt_at, OutboxEvent.event_id)
                .limit(1)
                .with_for_update(skip_locked=True, of=OutboxEvent)
            ).first()
            if row is None:
                return None
            event, kind = row
            if event.attempt_count >= self.max_attempts:
                event.status = "dead_letter"
                event.last_error = "dispatch_outcome_unknown"
                event.lease_owner = event.lease_until = None
                return Claim(event.event_id, event.aggregate_id, kind, "", event.attempt_count)
            token = new_uuid()
            event.status = "claimed"
            event.attempt_count += 1
            event.lease_owner = token
            event.lease_until = now + self.lease
            return Claim(event.event_id, event.aggregate_id, kind, token, event.attempt_count)

    def _finish(self, claim: Claim, *, sent: bool) -> None:
        with self.sessions.begin() as db:
            now = self._now(db)
            if sent:
                values = {"status": "published", "published_at": now, "last_error": None}
            else:
                values = {
                    "status": "failed" if claim.attempt < self.max_attempts else "dead_letter",
                    "next_attempt_at": now
                    + timedelta(seconds=min(2 ** min(claim.attempt - 1, 9), 300)),
                    "last_error": "dispatch_not_confirmed",
                }
            db.execute(
                update(OutboxEvent)
                .where(
                    OutboxEvent.event_id == claim.event_id,
                    OutboxEvent.status == "claimed",
                    OutboxEvent.lease_owner == claim.token,
                    OutboxEvent.lease_until
                    > (
                        func.clock_timestamp()
                        if self.clock is None and db.get_bind().dialect.name == "postgresql"
                        else now
                    ),
                )
                .values(**values, lease_owner=None, lease_until=None)
            )

    def run_batch(self, limit: int = 100) -> int:
        if not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        attempted = 0
        for _ in range(limit):
            claim = self._claim()
            if claim is None:
                break
            if not claim.token:
                continue
            attempted += 1
            try:
                self.send(claim.job_kind, claim.job_id, claim.event_id)
            except Exception:
                self._finish(claim, sent=False)
            else:
                self._finish(claim, sent=True)
        return attempted
