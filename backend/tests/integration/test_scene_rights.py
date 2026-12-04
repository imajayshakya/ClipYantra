"""CON-001: a queued receipt is not a permanent grant to process media."""

import pytest
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session, sessionmaker
from fastapi.testclient import TestClient
from celery import Celery

from app.db.models import OutboxEvent, ProcessingJob, Scene, SourceRecord, SourceRights
from app.services import scene_detection_job as worker

# Use shared fixtures from conftest
from tests.integration.conftest import PATH, client_for, submit


def declare(db: Session, value: str | None) -> None:
    db.execute(delete(SourceRights).where(SourceRights.source_id == "source"))
    if value is not None:
        db.add(SourceRights(source_id="source", rights_declaration=value))


@pytest.mark.parametrize("declaration", [None, "unknown_blocked", "unrecognized"])
def test_denied_declaration_blocks_admission_and_retry(
    seeded: tuple[Session, TestClient, Celery], declaration: str | None
) -> None:
    sessions, client, test_celery = seeded
    with sessions.begin() as db:
        declare(db, "owned")
    job = submit(client)["job_id"]
    with sessions.begin() as db:
        db.get_one(ProcessingJob, job).status = "failed"
        declare(db, declaration)
    assert client.post(PATH + "/detect", json={"threshold": 0.7}).status_code == 403
    assert client.post(PATH + "/detect/retry", json={"failed_job_id": job}).status_code == 403
    with sessions() as db:
        assert db.query(ProcessingJob).count() == db.query(OutboxEvent).count() == 1


def test_declaration_does_not_authorize_media_from_a_different_source_workspace(
    seeded: tuple[Session, TestClient, Celery],
) -> None:
    sessions, client, test_celery = seeded
    with sessions.begin() as db:
        db.execute(
            update(SourceRecord).where(SourceRecord.id == "source").values(workspace_id="two")
        )
    assert client_for(seeded).post(PATH + "/detect", json={}).status_code == 403
    with sessions() as db:
        assert db.query(ProcessingJob).count() == db.query(OutboxEvent).count() == 0


def test_keyframe_retry_and_legacy_delivery_check_rights(
    seeded: tuple[Session, TestClient, Celery], monkeypatch: pytest.MonkeyPatch
) -> None:
    sessions, client, test_celery = seeded
    from app.api.v1.endpoints import scenes as endpoints

    with sessions.begin() as db:
        declare(db, None)
        db.add(Scene(id="existing", media_asset_id="asset", start_ms=0, end_ms=1000))
    monkeypatch.setattr(
        endpoints, "_storage", lambda *_: pytest.fail("keyframe retry accessed storage")
    )
    monkeypatch.setattr(worker, "_storage", lambda: pytest.fail("legacy task accessed storage"))
    assert client_for(seeded).post(PATH + "/existing/retry", json={}).status_code == 403
    with pytest.raises(PermissionError):
        worker.detect_scenes_task.run(media_asset_id="asset", replace_legacy=True)
    with sessions() as db:
        assert db.get_one(Scene, "existing").keyframe_asset_id is None


@pytest.mark.parametrize("eligible", ["owned", "authorized", "public_domain"])
def test_revoked_declaration_blocks_worker_before_storage(
    seeded: tuple[Session, TestClient, Celery], monkeypatch: pytest.MonkeyPatch, eligible: str
) -> None:
    sessions, client, test_celery = seeded
    with sessions.begin() as db:
        declare(db, eligible)
    job = submit(client)["job_id"]
    with sessions.begin() as db:
        intent = db.execute(select(OutboxEvent.event_id)).scalar_one()
        declare(db, None if eligible == "owned" else "unknown_blocked")
    monkeypatch.setattr(worker, "_storage", lambda: pytest.fail("worker reached media storage"))
    with pytest.raises(PermissionError):
        worker.scene_detection_v1.run(job_id=job, event_id=intent, version=1)
    with sessions() as db:
        failed = db.get_one(ProcessingJob, job)
        assert (failed.status, failed.error, failed.lease_owner) == (
            "failed",
            {"code": "rights_declaration_blocked"},
            None,
        )
        assert db.query(Scene).count() == 0
