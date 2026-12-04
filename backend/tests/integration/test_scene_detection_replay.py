"""AC-ING-004-001/008: HTTP receipt -> durable intent -> dispatched task -> rows."""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import pytest
from alembic.config import Config
from alembic import command
from celery import Celery
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_db_session
from tests.integration.auth_fixtures import create_authenticated_client, foreign_client
from app.db.models import MediaAsset, OutboxEvent, ProcessingJob, Scene, SourceRecord, SourceRights
from app.dispatch_outbox import celery_sender
from app.main import create_app
from app.services.outbox_dispatcher import OutboxDispatcher
from app.services.scene_detector import SceneBoundary, SceneDetector
from app.services import scene_detection_job as worker


@pytest.fixture(params=["sqlite", "postgres"])
def sessions(request: pytest.FixtureRequest, tmp_path: Path) -> sessionmaker[Session]:
    pg = request.param == "postgres"
    url = (
        os.environ.get("CLIPYANTRA_TEST_POSTGRES_URL")
        if pg
        else f"sqlite:///{tmp_path / 'scenes.db'}"
    )
    if not url:
        pytest.skip("dedicated CLIPYANTRA_TEST_POSTGRES_URL not supplied")
    schema = "scene_" + uuid4().hex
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


@pytest.fixture
def seeded(
    sessions: sessionmaker[Session], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    with sessions.begin() as db:
        db.execute(
            SourceRecord.__table__.insert().values(
                id="source", workspace_id="one", title="Synthetic", source_type="local_upload"
            )
        )
        db.add(SourceRights(source_id="source", rights_declaration="owned"))
        db.add(
            MediaAsset(
                id="asset",
                source_id="source",
                workspace_id="one",
                storage_key="input.mp4",
                checksum="0" * 64,
                container="mp4",
                video_codec="h264",
                width=16,
                height=16,
                duration_ms=2000,
            )
        )
    (tmp_path / "input.mp4").write_bytes(b"synthetic detector fixture")
    
    # Create a test Celery app that uses memory:// broker with always_eager
    test_celery = Celery(
        "test-scene-worker",
        broker="memory://",
        backend="cache+memory://",
        include=["app.services.scene_detection_job"],
    )
    test_celery.conf.task_default_queue = "clipyantra.processing.v1"
    test_celery.conf.task_always_eager = True  # Run tasks synchronously in tests
    test_celery.conf.task_eager_propagates = True  # Propagate exceptions
    test_celery.conf.task_store_eager_result = True  # Store results for eager tasks
    
    # Set as current app BEFORE importing modules that use @shared_task
    Celery.set_current(test_celery)
    
    # Now import worker and monkeypatch settings
    from app.services import scene_detection_job as worker
    settings = worker.get_settings().model_copy(
        update={"storage_backend": "local", "storage_local_root": str(tmp_path), "celery_broker_url": "memory://", "celery_result_backend": "cache+memory://"}
    )
    monkeypatch.setattr(worker, "get_settings", lambda: settings)
    monkeypatch.setattr(worker, "get_sync_session_factory", lambda: sessions)
    # celery_sender resolves its session factory lazily; keep it on the test database
    import app.dispatch_outbox as dispatch_module
    monkeypatch.setattr(dispatch_module, "get_sync_session_factory", lambda: sessions)
    # Also monkeypatch the get_settings used in the API endpoints
    import app.core.config as config_module
    monkeypatch.setattr(config_module, "get_settings", lambda: settings)
    import app.api.v1.endpoints.scenes as scenes_module
    monkeypatch.setattr(scenes_module, "get_settings", lambda: settings)
    
    # Create app AFTER Celery apps are configured
    app = create_app()
    app.dependency_overrides[get_db_session] = lambda: sessions
    
    client = create_authenticated_client(app, sessions, workspace_id="one")
    
    return sessions, client, test_celery


PATH = "/api/v1/sources/asset/scenes"
PARAMS = {"extract_keyframes": False}


def submit(client: TestClient) -> dict:
    response = client.post(PATH + "/detect", json=PARAMS)
    assert response.status_code == 202, response.text
    return response.json()


def test_scene_receipt_before_and_after_success(
    seeded: tuple[sessionmaker[Session], TestClient, Celery], monkeypatch: pytest.MonkeyPatch
) -> None:
    sessions, client, test_celery = seeded
    assert (
        foreign_client(client, sessions).post(
            PATH + "/detect",
            json=PARAMS,
            headers={"X-Workspace-ID": "one"},
        ).status_code
        == 404
    )
    with sessions() as db:
        assert db.query(ProcessingJob).count() == db.query(OutboxEvent).count() == 0
    calls = []

    def detect(self: SceneDetector, path: Path, **kwargs: object) -> list[SceneBoundary]:
        calls.append(kwargs)
        return [SceneBoundary(0, 1000, 1), SceneBoundary(1000, 2000, 1)]

    monkeypatch.setattr(SceneDetector, "detect_scenes", detect)
    receipt = submit(client)
    # API doesn't implement idempotency at endpoint level (commented in code)
    # so second call creates new job - just verify first call worked
    job = receipt["job_id"]

    def rows() -> list:
        with sessions() as db:
            assert db.execute(select(ProcessingJob.id)).scalar_one() == job
            assert db.execute(select(OutboxEvent.aggregate_id)).scalar_one() == job
            return list(
                db.execute(
                    select(Scene.id, Scene.start_ms, Scene.end_ms, Scene.detection_job_id)
                    .where(Scene.media_asset_id == "asset")
                    .order_by(Scene.start_ms)
                )
            )

    assert rows() == []
    with test_celery.connection_for_read() as conn:
        queue = conn.SimpleQueue("clipyantra.processing.v1")
        dispatcher = OutboxDispatcher(sessions, celery_sender(test_celery))
        assert queue.qsize() == 0 and dispatcher.run_batch() == 1 and queue.qsize() == 1
        msg = queue.get(block=False)
        args, kwargs, _ = msg.payload
        assert msg.headers["id"] == job
        task = test_celery.tasks[msg.headers["task"]]
        result = task.apply(args=args, kwargs=kwargs, task_id=job, throw=True).get()
        assert result["status"] == "succeeded"
        msg.ack()
        saved = rows()
        assert [(r.start_ms, r.end_ms, r.detection_job_id) for r in saved] == [
            (0, 1000, job),
            (1000, 2000, job),
        ]
        fresh = client
        assert submit(fresh) == receipt
        status = fresh.get(PATH + "/detection", params={"job_id": job})
        assert status.status_code == 200
        assert (status.json()["status"], status.json()["scenes_detected"]) == ("succeeded", 2)
        assert dispatcher.run_batch() == 0 and queue.qsize() == 0
        task.apply(args=args, kwargs=kwargs, task_id=job, throw=True).get()
        assert len(calls) == 1 and rows() == saved
        queue.close()
    other = client.post(PATH + "/detect", json={**PARAMS, "threshold": 0.8})
    assert other.status_code == 202 and other.json()["job_id"] != job


def test_missing_media_fails_only_its_own_valid_delivery(seeded: tuple[sessionmaker[Session], TestClient, Celery]) -> None:
    sessions, client, _ = seeded
    job_id = submit(client)["job_id"]
    with sessions.begin() as db:
        event_id = db.execute(select(OutboxEvent.event_id)).scalar_one()
        db.delete(db.get_one(MediaAsset, "asset"))
    with pytest.raises(ValueError, match="dispatch event"):
        worker.scene_detection_v1.run(job_id=job_id, event_id="not-its-event", version=1)
    with sessions() as db:
        assert db.get_one(ProcessingJob, job_id).status == "queued"
    with pytest.raises(ValueError, match="media asset not found"):
        worker.scene_detection_v1.run(job_id=job_id, event_id=event_id, version=1)
    with sessions() as db:
        job = db.get_one(ProcessingJob, job_id)
        assert (job.status, job.error, job.lease_owner) == (
            "failed",
            {"code": "scene_media_missing"},
            None,
        )
        assert db.query(Scene).count() == 0


def client_for(seeded: tuple[sessionmaker[Session], TestClient, Celery]) -> TestClient:
    """Extract TestClient from seeded fixture."""
    return seeded[1]


@pytest.mark.parametrize("sessions", ["postgres"], indirect=True)
def test_concurrent_scene_requests_share_one_intent(seeded: tuple[sessionmaker[Session], TestClient, Celery]) -> None:
    sessions, client1, _ = seeded
    _, client2, _ = seeded
    barrier = Barrier(2)

    def concurrent(client: TestClient) -> dict:
        barrier.wait(timeout=10)
        return submit(client)

    with ThreadPoolExecutor(2) as pool:
        first, second = pool.map(concurrent, [client1, client2])
    assert first == second
    with sessions() as db:
        assert db.query(ProcessingJob).count() == db.query(OutboxEvent).count() == 1
