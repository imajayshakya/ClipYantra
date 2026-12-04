"""R4: retry one failed predecessor without duplicating or losing work."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import pytest
from alembic.config import Config
from alembic import command
from celery import Celery
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_db_session
from tests.integration.auth_fixtures import create_authenticated_client, foreign_client
from app.db.models import (
    KeyframeCleanup,
    MediaAsset,
    OutboxEvent,
    ProcessingJob,
    Scene,
    SourceRecord,
    SourceRights,
)
from app.dispatch_outbox import celery_sender
from app.main import create_app
from app.services import scene_detection_job as worker
from app.services.keyframe_extractor import KeyframeResult
from app.services.keyframe_persistence import replace_keyframe
from app.services.outbox_dispatcher import OutboxDispatcher
from app.services.scene_detector import SceneBoundary, SceneDetector


@pytest.fixture(params=["sqlite"])
def sessions(request: pytest.FixtureRequest, tmp_path: Path) -> sessionmaker[Session]:
    url = f"sqlite:///{tmp_path / 'scenes.db'}"
    engine = create_engine(url)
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
    # Also monkeypatch get_sync_session_factory for dispatch_outbox
    import app.dispatch_outbox as dispatch_module
    monkeypatch.setattr(dispatch_module, "get_sync_session_factory", lambda: sessions)
    # Also monkeypatch the get_settings used in the API endpoints
    import app.core.config as config_module
    monkeypatch.setattr(config_module, "get_settings", lambda: settings)
    import app.api.v1.endpoints.scenes as scenes_module
    monkeypatch.setattr(scenes_module, "get_settings", lambda: settings)
    app = create_app()
    app.dependency_overrides[get_db_session] = lambda: sessions
    
    client = create_authenticated_client(app, sessions, workspace_id="one")
    
    return sessions, client, test_celery


PATH = "/api/v1/sources/asset/scenes"

def client_for(seeded):
    """A new transport with the same real owner and database."""
    sessions, old_client, _test_celery = seeded
    app = create_app()
    app.dependency_overrides[get_db_session] = lambda: sessions
    new_client = TestClient(app)
    new_client.headers["Authorization"] = old_client.headers["Authorization"]
    return new_client

RETRY = PATH + "/detect/retry"


def deliver(
    db: sessionmaker[Session],
    client: Celery,
    job: str,
    *,
    clock: Callable[[], datetime] | None = None,
) -> Callable[[], dict]:
    dispatcher = OutboxDispatcher(db, celery_sender(client), clock=clock)
    with client.connection_for_read() as conn:
        queue = conn.SimpleQueue("clipyantra.processing.v1")
        try:
            assert dispatcher.run_batch() == 1
            msg = queue.get(block=False)
            assert msg.headers["id"] == job
            task = client.tasks[msg.headers["task"]]
            args, kwargs, _ = msg.payload
            msg.ack()
            return lambda: task.apply(args=args, kwargs=kwargs, task_id=job, throw=True).get()
        finally:
            queue.close()





@pytest.fixture
def failed(seeded: tuple[sessionmaker[Session], TestClient, Celery], monkeypatch: pytest.MonkeyPatch) -> str:
    sessions, client, test_celery = seeded
    response = client.post(
        PATH + "/detect",
        json={"threshold": 0.7, "extract_keyframes": False, "min_scene_duration_ms": 750},
    )
    assert response.status_code == 202
    job = response.json()["job_id"]
    monkeypatch.setattr(
        SceneDetector, "detect_scenes", lambda *_a, **_kw: [SceneBoundary(0, 2001, 1)]
    )
    with pytest.raises(worker.InvalidSceneRange):
        deliver(sessions, test_celery, job)()
    assert client.get(PATH + "/detection", params={"job_id": job}).json()["status"] == "failed"
    return job


def attach_frame(db: sessionmaker[Session], scene_id: str) -> MediaAsset:
    with db() as s:
        original = s.get_one(MediaAsset, "asset")
        s.expunge(original)
    return replace_keyframe(
        db, worker._storage(), original, scene_id, KeyframeResult(b"scene fixture", "png", 1, 1)
    )


def test_retry_requires_failed_predecessor(seeded: tuple[sessionmaker[Session], TestClient, Celery], failed: str) -> None:
    sessions, client, test_celery = seeded
    assert client.post(RETRY, json={}).status_code == 422
    assert client.post(RETRY, json={"failed_job_id": "bad"}).status_code == 422
    assert client.post(RETRY, json={"failed_job_id": str(uuid4())}).status_code == 404
    assert (
        foreign_client(client, sessions).post(
            RETRY, json={"failed_job_id": failed}, headers={"X-Workspace-ID": "one"}
        ).status_code
        == 404
    )
    with sessions.begin() as s:
        s.execute(
            SourceRecord.__table__.insert().values(
                id="s2", workspace_id="one", title="two", source_type="local_upload"
            )
        )
        s.add(
            MediaAsset(
                id="a2",
                source_id="s2",
                workspace_id="one",
                storage_key="v",
                checksum="0" * 64,
                container="mp4",
                video_codec="h264",
                duration_ms=2000,
                width=16,
                height=16,
            )
        )
    assert (
        client.post(RETRY.replace("/asset/", "/a2/"), json={"failed_job_id": failed}).status_code
        == 404
    )
    with sessions.begin() as s:
        intent = s.execute(
            select(OutboxEvent).where(OutboxEvent.aggregate_id == failed)
        ).scalar_one()
        intent.payload = {
            **intent.payload,
            "params": {**intent.payload["params"], "keyframe_quality": 101},
        }
    assert client.post(RETRY, json={"failed_job_id": failed}).status_code == 409
    original = client.post(PATH + "/detect", json={}).json()["job_id"]
    assert client.post(RETRY, json={"failed_job_id": original}).status_code == 409
    with sessions() as db:
        assert db.query(ProcessingJob).count() == db.query(OutboxEvent).count() == 2


def test_retry_outage_replay_and_scoped_replacement(
    seeded: tuple[sessionmaker[Session], TestClient, Celery], failed: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    sessions, client, test_celery = seeded
    payload = {"failed_job_id": failed, "threshold": 0.6}
    seen = []

    def detect(*args: object, **kw: object) -> list[SceneBoundary]:
        seen.append(kw)
        return [SceneBoundary(0, 2000, 1)]

    monkeypatch.setattr(SceneDetector, "detect_scenes", detect)
    sibling = client.post(PATH + "/detect", json={"extract_keyframes": False}).json()["job_id"]
    deliver(sessions, test_celery, sibling)()
    with sessions.begin() as s:
        sibling_row = s.execute(
            select(Scene.id).where(Scene.detection_job_id == sibling)
        ).scalar_one()
        for row_id, parent in [("stale", failed), ("legacy", None)]:
            s.add(
                Scene(
                    id=row_id,
                    media_asset_id="asset",
                    detection_job_id=parent,
                    start_ms=0,
                    end_ms=1000,
                )
            )
    stale_frame = attach_frame(sessions, "stale")
    sibling_frame = attach_frame(sessions, sibling_row)
    with sessions.begin() as s:
        s.add(
            Scene(
                id="shared-stale",
                media_asset_id="asset",
                detection_job_id=failed,
                start_ms=1000,
                end_ms=1500,
                keyframe_asset_id=sibling_frame.id,
            )
        )
    response = client.post(RETRY, json=payload)
    assert response.status_code == 202
    receipt = response.json()
    job = receipt["job_id"]
    assert job != failed
    now = datetime.now(UTC) + timedelta(seconds=1)

    def refuse(*args: str) -> None:
        raise ConnectionRefusedError("test transport")

    assert OutboxDispatcher(sessions, refuse, clock=lambda: now).run_batch() == 1
    fresh = client_for(seeded)
    assert fresh.post(RETRY, json={**payload, "min_scene_duration_ms": 750}).json() == receipt
    assert fresh.post(RETRY, json={**payload, "threshold": 0.8}).status_code == 409
    assert fresh.get(PATH + "/detection", params={"job_id": job}).json()["status"] == "queued"
    with sessions() as s:
        assert s.query(ProcessingJob).count() == s.query(OutboxEvent).count() == 3
        ev = s.execute(select(OutboxEvent).where(OutboxEvent.aggregate_id == job)).scalar_one()
        assert ev.status == "failed" and ev.payload["failed_job_id"] == failed
        assert (
            ev.payload["params"]["extract_keyframes"] is False
            and ev.payload["params"]["min_scene_duration_ms"] == 750
        )
    run = deliver(sessions, test_celery, job, clock=lambda: now + timedelta(seconds=5))
    result = run()
    assert result["status"] == "succeeded"
    assert seen[-1] == {"threshold": 0.6, "min_duration_ms": 750}
    with sessions() as s:
        row = s.execute(select(Scene.id).where(Scene.detection_job_id == job)).scalar_one()
        assert s.get(Scene, "stale") is None
        assert s.get(Scene, "legacy") and s.get(Scene, "shared-stale") is None
        assert s.get_one(Scene, sibling_row).keyframe_asset_id == sibling_frame.id
        assert s.get(MediaAsset, stale_frame.id) is None and not worker._storage().file_exists(
            stale_frame.storage_key
        )
        assert (
            s.get(MediaAsset, sibling_frame.id)
            and worker._storage().retrieve_file(sibling_frame.storage_key) == b"scene fixture"
        )
        assert s.get_one(ProcessingJob, failed).status == "failed"
    assert fresh.post(RETRY, json=payload).json() == receipt
    assert run()["idempotent"] and len(seen) == 2
    assert OutboxDispatcher(sessions, celery_sender(test_celery)).run_batch() == 0
    with sessions() as s:
        assert s.get(Scene, row) is not None
    assert fresh.get(PATH + "/detection", params={"job_id": job}).json()["status"] == "succeeded"


def test_replacement_rollback_and_chain(
    seeded: tuple[sessionmaker[Session], TestClient, Celery], failed: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    sessions, client, test_celery = seeded
    payload = {"failed_job_id": failed}
    job = client.post(RETRY, json=payload).json()["job_id"]
    with sessions.begin() as s:
        s.add(
            Scene(id="old", media_asset_id="asset", detection_job_id=failed, start_ms=0, end_ms=500)
        )
    old_frame = attach_frame(sessions, "old")
    with sessions() as s:
        e = s.execute(
            select(OutboxEvent.event_id).where(OutboxEvent.aggregate_id == job)
        ).scalar_one()
    with monkeypatch.context() as patch:
        patch.setattr(
            SceneDetector, "detect_scenes", lambda *_a, **_kw: [SceneBoundary(0, 2000, 1)]
        )

        def reject(*args: object) -> None:
            raise ValueError("injected scene insert failure")

        event.listen(Scene, "before_insert", reject)
        try:
            with pytest.raises(worker.RetryAnalysis):
                worker._consume(sessions, job, e)
        finally:
            event.remove(Scene, "before_insert", reject)
    with sessions() as s:
        assert s.get(Scene, "old") and not s.query(Scene).filter_by(detection_job_id=job).count()
        assert s.get_one(Scene, "old").keyframe_asset_id == old_frame.id
        assert (
            s.get(MediaAsset, old_frame.id)
            and worker._storage().retrieve_file(old_frame.storage_key) == b"scene fixture"
        )
        assert s.query(KeyframeCleanup).count() == 0
        assert s.get_one(ProcessingJob, job).status == "retrying"
    with pytest.raises(worker.InvalidSceneRange):
        deliver(sessions, test_celery, job)()
    child = client.post(RETRY, json={"failed_job_id": job})
    assert child.status_code == 202 and child.json()["job_id"] not in {job, failed}
    assert client.post(RETRY, json=payload).json()["job_id"] == job


# @pytest.mark.skip(reason="Requires postgres fixture")
# @pytest.mark.parametrize("sessions", ["postgres"], indirect=True)
# def test_concurrent_identical_retries(seeded: tuple[sessionmaker[Session], TestClient, Celery], failed: str) -> None:
#     barrier = Barrier(3)
#
#     def submit(_: int):
#         sessions, client, test_celery = seeded
#         barrier.wait(10)
#         response = client.post(RETRY, json={"failed_job_id": failed})
#         assert response.status_code == 202
#         return response.json()
#
#     with ThreadPoolExecutor(3) as pool:
#         r1, r2, r3 = pool.map(submit, range(3))
#     assert r1 == r2 == r3
#     with sessions() as s:
#         assert s.query(ProcessingJob).count() == s.query(OutboxEvent).count() == 2
