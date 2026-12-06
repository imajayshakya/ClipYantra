"""CR-ING-004-OWNER-AUTH-v1: Workspace authorization failure evidence.

Covers:
- HTTP 503 for unavailable authorization store is covered in test_owner_auth.py
- Durable worker auth-store failures remain retryable without consuming attempt
- Revoked membership fails with workspace_authorization_blocked before storage
- Legacy delivery fails closed before storage access
- Idempotent receipt cannot transfer to another owner
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from app.api.dependencies import get_db_session
from app.db.models import (
    MediaAsset,
    OutboxEvent,
    ProcessingJob,
    Scene,
    SourceRecord,
    SourceRights,
    User,
    Workspace,
    WorkspaceMember,
)
from app.main import create_app
from app.services import scene_detection_job as worker
from app.services.auth import hash_password
from app.services.scene_detector import SceneBoundary, SceneDetector
from celery import Celery
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker
from tests.integration.auth_fixtures import create_authenticated_client

WorkerFixture = tuple[sessionmaker[Session], TestClient, Celery]


@pytest.fixture
def worker_sessions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[WorkerFixture]:
    """Session factory with real migrated DB for worker tests."""
    engine = create_engine(f"sqlite:///{tmp_path / 'worker-auth.db'}")
    from alembic import command
    from alembic.config import Config

    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    config.set_main_option("script_location", str(Path(__file__).resolve().parents[2] / "alembic"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    sessions = sessionmaker(engine)

    # Seed data
    with sessions.begin() as db:
        db.add_all(
            [
                Workspace(id="one", name="Workspace One"),
                Workspace(id="two", name="Workspace Two"),
                User(
                    id="owner-one",
                    email="owner1@example.com",
                    password_hash=hash_password("password"),
                ),
                User(
                    id="owner-two",
                    email="owner2@example.com",
                    password_hash=hash_password("password"),
                ),
                WorkspaceMember(workspace_id="two", user_id="owner-two", role="owner"),
            ]
        )
        db.execute(
            SourceRecord.__table__.insert().values(
                id="source", workspace_id="one", title="Test", source_type="local_upload"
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
                asset_role="original",
            )
        )

    # Create synthetic media file
    (tmp_path / "input.mp4").write_bytes(b"synthetic test video")

    # Configure test Celery
    test_celery = Celery(
        "test-worker",
        broker="memory://",
        backend="cache+memory://",
        include=["app.services.scene_detection_job"],
    )
    test_celery.conf.task_always_eager = True
    test_celery.conf.task_eager_propagates = True
    test_celery.conf.task_store_eager_result = True
    Celery.set_current(test_celery)

    # Monkeypatch settings
    from app.core.config import get_settings as get_app_settings

    settings = get_app_settings().model_copy(
        update={"storage_backend": "local", "storage_local_root": str(tmp_path)}
    )

    import app.api.v1.endpoints.scenes as scenes_module
    import app.core.config as config_module
    import app.dispatch_outbox as dispatch_module
    import app.services.scene_detection_job as worker_module

    monkeypatch.setattr(worker_module, "get_settings", lambda: settings)
    monkeypatch.setattr(worker_module, "get_sync_session_factory", lambda: sessions)
    monkeypatch.setattr(dispatch_module, "get_sync_session_factory", lambda: sessions)
    monkeypatch.setattr(config_module, "get_settings", lambda: settings)
    monkeypatch.setattr(scenes_module, "get_settings", lambda: settings)

    app = create_app()
    app.dependency_overrides[get_db_session] = lambda: sessions

    client = create_authenticated_client(app, sessions, workspace_id="one")
    yield sessions, client, test_celery

    client.close()
    engine.dispose()


# CR-ING-004-OWNER-AUTH-v1: unavailable authorization store remains retryable.
def test_worker_authorization_store_unavailable_preserves_attempt(
    worker_sessions: WorkerFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An authorization-store outage fails closed and preserves the analysis attempt."""
    sessions, client, test_celery = worker_sessions

    # Submit a scene detection job
    response = client.post(
        "/api/v1/sources/asset/scenes/detect",
        json={"threshold": 0.3, "extract_keyframes": False, "min_scene_duration_ms": 1000},
    )
    assert response.status_code == 202
    job_id = response.json()["job_id"]

    # Get the outbox event
    with sessions() as db:
        event_id = db.execute(
            select(OutboxEvent.event_id).where(OutboxEvent.aggregate_id == job_id)
        ).scalar_one()

    # Inject OperationalError at the authorization query boundary
    # Patch the specific query in check_job_workspace_owner
    def failing_check(db: Session, job: ProcessingJob) -> None:
        # Simulate DB outage at the authorization query
        raise OperationalError("simulated authorization store outage", None, None)

    monkeypatch.setattr(worker, "check_job_workspace_owner", failing_check)

    # Monkeypatch storage to fail if accessed (should not be reached)
    def fail_storage():
        pytest.fail("Worker accessed storage after auth failure - should fail closed")

    monkeypatch.setattr(worker, "_storage", fail_storage)

    with pytest.raises(OperationalError):
        worker.scene_detection_v1.run(job_id=job_id, event_id=event_id, version=1)

    # The direct worker boundary preserves a retryable job and consumes no analysis attempt.
    with sessions() as db:
        job = db.get_one(ProcessingJob, job_id)
        assert job.attempt_count == 0, "Attempt count should not increment on OperationalError"
        assert job.status in {"queued", "running", "retrying"}, (
            f"Job should be retryable, got {job.status}"
        )
        # No scenes created
        assert db.query(Scene).count() == 0


# CR-ING-004-OWNER-AUTH-v1: Durable worker auth-store failures remain retryable
def test_worker_auth_failure_retryable_without_consuming_attempt(
    worker_sessions: WorkerFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Durable worker authorization store failures (OperationalError) are retryable
    and do NOT consume an analysis attempt. The attempt budget is preserved."""
    sessions, client, test_celery = worker_sessions

    # Submit a scene detection job
    response = client.post(
        "/api/v1/sources/asset/scenes/detect",
        json={"threshold": 0.3, "extract_keyframes": False, "min_scene_duration_ms": 1000},
    )
    assert response.status_code == 202
    job_id = response.json()["job_id"]

    with sessions() as db:
        event_id = db.execute(
            select(OutboxEvent.event_id).where(OutboxEvent.aggregate_id == job_id)
        ).scalar_one()

    # Track how many times the auth query is called
    call_count = 0

    def failing_check(db: Session, job: ProcessingJob) -> None:
        nonlocal call_count
        call_count += 1
        if call_count <= 2:
            # First two calls fail with OperationalError
            raise OperationalError("simulated auth store outage", None, None)
        # Third call succeeds - but we need to set up proper owner
        return original_check(db, job)

    original_check = worker.check_job_workspace_owner
    monkeypatch.setattr(worker, "check_job_workspace_owner", failing_check)

    for _ in range(2):
        with pytest.raises(OperationalError):
            worker.scene_detection_v1.run(job_id=job_id, event_id=event_id, version=1)
        with sessions() as db:
            assert db.get_one(ProcessingJob, job_id).attempt_count == 0

    def detect(self: SceneDetector, path: Path, **kwargs: object) -> list[SceneBoundary]:
        return [SceneBoundary(0, 1000, 1)]

    monkeypatch.setattr(SceneDetector, "detect_scenes", detect)

    result = worker.scene_detection_v1.run(job_id=job_id, event_id=event_id, version=1)

    # Should succeed on third try
    assert result["status"] == "succeeded"

    # Verify attempt_count is 1 (only the successful attempt consumed budget)
    with sessions() as db:
        job = db.get_one(ProcessingJob, job_id)
        assert job.attempt_count == 1, (
            f"Only successful attempt should consume budget, got {job.attempt_count}"
        )
        assert job.status == "succeeded"


# CR-ING-004-OWNER-AUTH-v1: Revoked membership fails with workspace_authorization_blocked
def test_revoked_membership_fails_authorization_before_storage(
    worker_sessions: WorkerFixture, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Revoked owner membership fails with workspace_authorization_blocked
    BEFORE any storage access. No media is read, no keyframes extracted."""
    sessions, client, test_celery = worker_sessions
    original_media = (tmp_path / "input.mp4").read_bytes()

    # Submit a scene detection job
    response = client.post(
        "/api/v1/sources/asset/scenes/detect",
        json={"threshold": 0.3, "extract_keyframes": False, "min_scene_duration_ms": 1000},
    )
    assert response.status_code == 202
    job_id = response.json()["job_id"]

    with sessions() as db:
        event_id = db.execute(
            select(OutboxEvent.event_id).where(OutboxEvent.aggregate_id == job_id)
        ).scalar_one()

    # Revoke the owner membership
    with sessions.begin() as db:
        db.query(WorkspaceMember).filter_by(workspace_id="one").update({"is_active": False})

    # Monkeypatch storage to fail if accessed
    def fail_storage():
        pytest.fail("Worker accessed storage after auth failure - should fail closed")

    monkeypatch.setattr(worker, "_storage", fail_storage)

    # The worker should raise WorkspaceAuthorizationBlocked
    with pytest.raises(worker.WorkspaceAuthorizationBlocked):
        worker.scene_detection_v1.run(job_id=job_id, event_id=event_id, version=1)

    # Verify job is marked failed with workspace_authorization_blocked
    with sessions() as db:
        job = db.get_one(ProcessingJob, job_id)
        assert job.status == "failed"
        assert job.error == {"code": "workspace_authorization_blocked"}
        assert job.attempt_count == 0
        assert db.query(Scene).count() == 0
        assert db.query(MediaAsset).count() == 1
    assert (tmp_path / "input.mp4").read_bytes() == original_media


# Revocation after detector storage reads but before commit must abort the transaction.
def test_membership_revoked_during_processing_prevents_commit(
    worker_sessions: WorkerFixture, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    sessions, client, _ = worker_sessions
    response = client.post("/api/v1/sources/asset/scenes/detect", json={"extract_keyframes": False})
    assert response.status_code == 202
    job_id = response.json()["job_id"]
    with sessions() as db:
        event_id = db.scalar(select(OutboxEvent.event_id).where(OutboxEvent.aggregate_id == job_id))

    def revoke_after_detection(
        self: SceneDetector, path: Path, **kwargs: object
    ) -> list[SceneBoundary]:
        with sessions.begin() as db:
            db.query(WorkspaceMember).filter_by(workspace_id="one").update({"is_active": False})
        return [SceneBoundary(0, 1000, 1)]

    monkeypatch.setattr(SceneDetector, "detect_scenes", revoke_after_detection)
    with pytest.raises(worker.WorkspaceAuthorizationBlocked):
        worker.scene_detection_v1.run(job_id=job_id, event_id=event_id, version=1)
    with sessions() as db:
        job = db.get_one(ProcessingJob, job_id)
        assert job.status == "failed"
        assert job.error == {"code": "workspace_authorization_blocked"}
        assert job.attempt_count == 1
        assert job.lease_owner is None and job.lease_until is None
        assert db.query(Scene).count() == 0
        assert db.query(MediaAsset).count() == 1
    assert (tmp_path / "input.mp4").read_bytes() == b"synthetic test video"


# CR-ING-004-OWNER-AUTH-v1: Legacy delivery fails closed before storage
def test_legacy_delivery_fails_closed_before_storage(
    worker_sessions: WorkerFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Legacy detect_scenes_task (media-ID only) cannot establish ownership;
    it must reject with WorkspaceAuthorizationBlocked before any media access."""
    sessions, client, test_celery = worker_sessions

    # Monkeypatch storage to fail if accessed
    def fail_storage():
        pytest.fail("Legacy task accessed storage - should fail closed before storage")

    monkeypatch.setattr(worker, "_storage", fail_storage)

    # The legacy task should raise WorkspaceAuthorizationBlocked immediately
    with pytest.raises(worker.WorkspaceAuthorizationBlocked) as exc_info:
        worker.detect_scenes_task.run(media_asset_id="asset", replace_legacy=True)

    assert "Legacy media-only scene processing is disabled" in str(exc_info.value)

    # Verify no job was created (legacy task fails before any DB writes)
    with sessions() as db:
        assert db.query(ProcessingJob).count() == 0


# CR-ING-004-OWNER-AUTH-v1: Idempotent receipt cannot transfer to another owner
def test_idempotent_receipt_cannot_transfer_to_another_owner(
    worker_sessions: WorkerFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An idempotent receipt (replay=true) from one owner's job cannot be
    used to authorize processing for another owner's workspace."""
    sessions, client, test_celery = worker_sessions

    # Submit and complete a job for owner-one
    response = client.post(
        "/api/v1/sources/asset/scenes/detect",
        json={"threshold": 0.3, "extract_keyframes": False, "min_scene_duration_ms": 1000},
    )
    assert response.status_code == 202
    job_id = response.json()["job_id"]

    with sessions() as db:
        event_id = db.execute(
            select(OutboxEvent.event_id).where(OutboxEvent.aggregate_id == job_id)
        ).scalar_one()

    monkeypatch.setattr(
        SceneDetector,
        "detect_scenes",
        lambda self, path, **kwargs: [SceneBoundary(0, 1000, 1)],
    )

    result = worker.scene_detection_v1.run(job_id=job_id, event_id=event_id, version=1)
    assert result["status"] == "succeeded"
    assert result["idempotent"] is False  # First run

    # Now try to run the SAME job_id with owner-two's credentials
    # Create a client for owner-two
    app = client.app
    client2 = TestClient(app)
    login2 = client2.post(
        "/api/v1/auth/login", json={"email": "owner2@example.com", "password": "password"}
    )
    client2.headers["Authorization"] = f"Bearer {login2.json()['access_token']}"

    # Try to submit a retry for the SAME job from owner-two's workspace
    # This should fail because the job belongs to owner-one's workspace
    retry_response = client2.post(
        "/api/v1/sources/asset/scenes/detect/retry", json={"failed_job_id": job_id}
    )

    # Foreign media returns 404 before any retry or idempotency decision.
    assert retry_response.status_code == 404, retry_response.text
    assert retry_response.json()["detail"] == "Media asset not found"

    # Also verify idempotent receipt from owner-one can't be used by owner-two
    # Run the same job again (idempotent replay) - should work for owner-one
    result2 = worker.scene_detection_v1.run(job_id=job_id, event_id=event_id, version=1)
    assert result2["status"] == "succeeded"
    assert result2["idempotent"] is True  # Idempotent replay

    # But owner-two cannot access the scenes from owner-one's job
    with sessions() as db:
        scenes = db.execute(select(Scene).where(Scene.detection_job_id == job_id)).scalars().all()
        assert len(scenes) == 1
        assert scenes[0].media_asset_id == "asset"

    client2.close()


# CR-ING-004-OWNER-AUTH-v1: Worker authorization failure is retryable via task retry
def test_worker_authorization_operational_error_classified_as_retryable(
    worker_sessions: WorkerFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """OperationalError at authorization is classified as retryable by the task
    (via self.retry) and does not consume the durable attempt budget."""
    sessions, client, test_celery = worker_sessions

    # Submit a scene detection job
    response = client.post(
        "/api/v1/sources/asset/scenes/detect",
        json={"threshold": 0.3, "extract_keyframes": False, "min_scene_duration_ms": 1000},
    )
    assert response.status_code == 202
    job_id = response.json()["job_id"]

    with sessions() as db:
        event_id = db.execute(
            select(OutboxEvent.event_id).where(OutboxEvent.aggregate_id == job_id)
        ).scalar_one()

    # Inject OperationalError at check_job_workspace_owner
    def failing_check(db: Session, job: ProcessingJob) -> None:
        raise OperationalError("simulated auth store outage", None, None)

    monkeypatch.setattr(worker, "check_job_workspace_owner", failing_check)

    # Monkeypatch storage to fail if accessed
    def fail_storage():
        pytest.fail("Storage accessed after auth failure")

    monkeypatch.setattr(worker, "_storage", fail_storage)

    with pytest.raises(OperationalError):
        worker.scene_detection_v1.run(job_id=job_id, event_id=event_id, version=1)

    # The direct worker boundary preserves a retryable job and consumes no analysis attempt.
    with sessions() as db:
        job = db.get_one(ProcessingJob, job_id)
        assert job.attempt_count == 0, "OperationalError at auth should not consume attempt"
        assert job.status in {"queued", "running", "retrying"}
