"""JOB-001 acceptance at the migrated database and broker boundaries."""

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier, Event
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from app.db.job_repository import JobRepository
from app.db.models import OutboxEvent, ProcessingJob
from app.dispatch_outbox import celery_sender
from app.services.outbox_dispatcher import OutboxDispatcher
from celery import Celery
from sqlalchemy import create_engine, event, select
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture(params=["sqlite", "postgres"])
def sessions(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    pg = request.param == "postgres"
    url = (
        os.environ.get("CLIPYANTRA_TEST_POSTGRES_URL")
        if pg
        else f"sqlite:///{tmp_path / 'jobs.db'}"
    )
    if not url:
        pytest.skip("dedicated CLIPYANTRA_TEST_POSTGRES_URL not supplied")
    schema = "job001_" + uuid4().hex
    admin = create_engine(url)
    if pg:
        assert admin.dialect.name == "postgresql"
        with admin.begin() as c:
            c.exec_driver_sql(f"CREATE SCHEMA {schema}")
    engine = (
        create_engine(url, connect_args={"options": "-csearch_path=" + schema}) if pg else admin
    )
    try:
        root = Path(__file__).resolve().parents[2]
        cfg = Config(str(root / "alembic.ini"))
        cfg.set_main_option("script_location", str(root / "alembic"))
        with engine.begin() as c:
            cfg.attributes["connection"] = c
            command.upgrade(cfg, "head")
        yield sessionmaker(engine)
    finally:
        engine.dispose()
        if pg:
            with admin.begin() as c:
                c.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
            admin.dispose()


def test_atomic_rollback_outage_replay_and_restart(sessions: sessionmaker[Session]) -> None:
    engine = sessions.kw["bind"]

    def reject_insert(conn: Connection, cursor: object, sql: str, *args: object) -> None:
        if sql.lstrip().startswith("INSERT INTO outbox_events"):
            raise RuntimeError("injected outbox constraint failure")

    event.listen(engine, "before_cursor_execute", reject_insert)

    def reserve() -> str:
        return JobRepository(sessions).reserve(
            "workspace",
            "scene_detection",
            "source/profile/config-v1",
            submitted_by_user_id="fixture-owner",
        )

    try:
        with pytest.raises(RuntimeError, match="injected outbox"):
            reserve()
    finally:
        event.remove(engine, "before_cursor_execute", reject_insert)
    with sessions() as s:
        assert s.query(ProcessingJob).count() == s.query(OutboxEvent).count() == 0
    job = reserve()
    with sessions() as s:
        entry = s.execute(select(OutboxEvent)).scalar_one()
        event_id = entry.event_id
        assert (entry.aggregate_id, entry.status, entry.attempt_count) == (job, "pending", 0)
    now = datetime.now(UTC) + timedelta(seconds=1)

    def refuse(kind: str, j: str, e: str) -> None:
        raise ConnectionRefusedError("private broker locator")

    assert OutboxDispatcher(sessions, refuse, clock=lambda: now).run_batch() == 1
    assert reserve() == job
    with sessions() as s:
        entry = s.execute(select(OutboxEvent)).scalar_one()
        assert entry.event_id == event_id and entry.status == "failed"
        assert entry.attempt_count == 1 and "private" not in (entry.last_error or "")
        assert entry.next_attempt_at.replace(tzinfo=UTC) > now
        assert s.execute(select(ProcessingJob.id)).scalar_one() == job
    with (
        Celery("probe", broker="memory://", set_as_current=False) as client,
        client.connection_for_read() as conn,
    ):
        queue = conn.SimpleQueue("clipyantra.processing.v1")
        assert queue.qsize() == 0
        # celery_sender resolves its session factory lazily; keep it on the test database
        import app.dispatch_outbox as dispatch_module

        dispatch_module.get_sync_session_factory = lambda: sessions
        dispatcher = OutboxDispatcher(
            sessions, celery_sender(client), clock=lambda: now + timedelta(seconds=5)
        )
        assert dispatcher.run_batch() == 1
        message = queue.get(block=False)
        assert message.headers["id"] == job
        assert message.payload[1] == {"job_id": job, "event_id": event_id, "version": 1}
        message.ack()
        assert dispatcher.run_batch() == 0 and queue.qsize() == 0
        queue.close()
    with sessions() as s:
        assert s.execute(select(OutboxEvent.status)).scalar_one() == "published"


def test_reservation_race_and_exclusive_dispatch(sessions: sessionmaker[Session]) -> None:
    repo = JobRepository(sessions)
    barrier = Barrier(4)

    def submit(_: int) -> str:
        barrier.wait(10)
        return repo.reserve(
            "one", "scene_detection", "asset-v1", submitted_by_user_id="fixture-owner"
        )

    with ThreadPoolExecutor(4) as pool:
        jobs = list(pool.map(submit, range(4)))
    assert len(set(jobs)) == 1
    started, release = Event(), Event()

    def hold(kind: str, job_id: str, event_id: str) -> None:
        started.set()
        assert release.wait(10)

    with ThreadPoolExecutor(1) as pool:
        first = pool.submit(OutboxDispatcher(sessions, hold).run_batch, 1)
        try:
            assert started.wait(10)
            assert OutboxDispatcher(sessions, hold).run_batch(1) == 0
        finally:
            release.set()
        assert first.result() == 1
    with sessions() as s:
        assert s.execute(select(OutboxEvent.status)).scalar_one() == "published"
    assert (
        repo.reserve("two", "scene_detection", "asset-v1", submitted_by_user_id="fixture-owner")
        != jobs[0]
    )


def test_stale_failed_ack_cannot_overwrite_recovery(sessions: sessionmaker[Session]) -> None:
    job = JobRepository(sessions).reserve(
        "one", "scene_detection", "v1", submitted_by_user_id="fixture-owner"
    )
    now = datetime.now(UTC) + timedelta(seconds=1)
    deliveries = []

    def lost_ack(kind: str, j: str, e: str) -> None:
        nonlocal now
        deliveries.append((j, e))
        now += timedelta(seconds=31)
        replacement = OutboxDispatcher(
            sessions, lambda _, j, e: deliveries.append((j, e)), clock=lambda: now
        )
        assert replacement.run_batch(1) == 1
        raise TimeoutError("unknown outcome")

    OutboxDispatcher(sessions, lost_ack, clock=lambda: now).run_batch(1)
    with sessions() as s:
        intent = s.execute(select(OutboxEvent)).scalar_one()
        assert (intent.status, intent.attempt_count) == ("published", 2)
        assert deliveries == [(job, intent.event_id)] * 2


@pytest.mark.parametrize("sessions", ["postgres"], indirect=True)
def test_ack_delayed_past_lease_cannot_publish(sessions: sessionmaker[Session]) -> None:
    engine = sessions.kw["bind"]
    JobRepository(sessions).reserve(
        "one", "scene_detection", "version-1", submitted_by_user_id="fixture-owner"
    )
    dispatcher = OutboxDispatcher(sessions, lambda *_: None, lease_seconds=1)

    def delay_ack(conn: Connection, cursor: object, sql: str, *args: object) -> None:
        if sql.startswith("UPDATE outbox_events") and "published_at=" in sql:
            conn.exec_driver_sql("SELECT pg_sleep(1.1)")

    event.listen(engine, "before_cursor_execute", delay_ack)
    try:
        assert dispatcher.run_batch(1) == 1
    finally:
        event.remove(engine, "before_cursor_execute", delay_ack)
    with sessions() as s:
        assert s.execute(select(OutboxEvent.status)).scalar_one() == "claimed"
    assert dispatcher.run_batch(1) == 1
    with sessions() as s:
        assert s.execute(select(OutboxEvent.status)).scalar_one() == "published"


def test_exhaustion_is_not_reset_by_replay(sessions: sessionmaker[Session]) -> None:
    repo = JobRepository(sessions)
    job = repo.reserve("one", "scene_detection", "v1", submitted_by_user_id="fixture-owner")
    now = datetime.now(UTC) + timedelta(seconds=1)

    def reject(kind: str, j: str, e: str) -> None:
        raise OSError("broker unavailable")

    dispatcher = OutboxDispatcher(sessions, reject, clock=lambda: now, max_attempts=2)
    assert dispatcher.run_batch() == 1
    assert dispatcher.run_batch() == 0
    now += timedelta(minutes=1)
    assert dispatcher.run_batch() == 1
    assert repo.reserve("one", "scene_detection", "v1", submitted_by_user_id="fixture-owner") == job
    now += timedelta(hours=1)
    assert dispatcher.run_batch() == 0
    with sessions() as s:
        intent = s.execute(select(OutboxEvent)).scalar_one()
        assert (intent.aggregate_id, intent.status, intent.attempt_count) == (job, "dead_letter", 2)
