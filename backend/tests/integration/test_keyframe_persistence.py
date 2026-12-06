"""R2 storage effects and scene metadata move together, including on retry."""

from pathlib import Path

import pytest
from app.db.job_repository import JobRepository
from app.db.models import KeyframeCleanup, MediaAsset, OutboxEvent, ProcessingJob, Scene
from app.schemas.scene import SceneDetectionRequest, SceneRetryRequest
from app.services import scene_detection_job as worker
from app.services.keyframe_extractor import KeyframeExtractor, KeyframeResult
from app.services.keyframe_persistence import replace_keyframe
from app.services.scene_detector import SceneBoundary, SceneDetector
from app.services.storage_adapter import LocalFilesystemAdapter, StorageConfig
from celery import Celery
from fastapi.testclient import TestClient
from sqlalchemy import event, inspect, select
from sqlalchemy.orm import Session


@pytest.fixture
def storage(tmp_path: Path) -> LocalFilesystemAdapter:
    return LocalFilesystemAdapter(StorageConfig(backend="local", local_root=str(tmp_path)))


FRAME = KeyframeResult(b"synthetic image", "png", 1, 1)


def scene_media(seeded: tuple[Session, TestClient, Celery]) -> MediaAsset:
    with seeded[0].begin() as db:
        media = db.get_one(MediaAsset, "asset")
        db.expunge(media)
        db.add(Scene(id="scene", media_asset_id=media.id, start_ms=0, end_ms=1000))
    return media


def test_partial_write_and_failed_delete_leave_intent(
    seeded: tuple[Session, TestClient, Celery],
    storage: LocalFilesystemAdapter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media = scene_media(seeded)
    sessions_obj = seeded[0]
    previous = replace_keyframe(sessions_obj, storage, media, "scene", FRAME)
    assert inspect(previous).detached and previous.asset_role == "keyframe"
    write = storage.store_file

    def partial(key: str, data: bytes) -> str:
        with sessions_obj() as db:
            assert db.get(KeyframeCleanup, key) is not None
        write(key, data[:1])
        raise OSError("write interrupted")

    def offline(key: str) -> bool:
        raise OSError("storage offline")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "store_file", partial)
        patch.setattr(storage, "delete_file", offline)
        with pytest.raises(OSError, match="write interrupted"):
            replace_keyframe(sessions_obj, storage, media, "scene", FRAME)
    with sessions_obj() as db:
        pending = db.execute(select(KeyframeCleanup.storage_key)).scalar_one()
        assert storage.retrieve_file(pending) == FRAME.image_bytes[:1]
        assert db.get_one(Scene, "scene").keyframe_asset_id == previous.id
    assert storage.retrieve_file(previous.storage_key) == FRAME.image_bytes
    current = replace_keyframe(sessions_obj, storage, media, "scene", FRAME)
    assert len({pending, previous.storage_key, current.storage_key}) == 3
    assert not storage.file_exists(previous.storage_key)
    assert storage.file_exists(media.storage_key)
    with sessions_obj() as db:
        assert db.get(MediaAsset, previous.id) is None
        assert db.get_one(Scene, "scene").keyframe_asset_id == current.id
        assert db.execute(select(KeyframeCleanup.storage_key)).scalar_one() == pending


def test_full_retry_retires_only_failed_predecessor_frames(
    seeded: tuple[Session, TestClient, Celery],
    storage: LocalFilesystemAdapter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sessions_obj = seeded[0]
    media = scene_media(seeded)
    old = replace_keyframe(sessions_obj, storage, media, "scene", FRAME)
    monkeypatch.setattr(
        SceneDetector, "detect_scenes", lambda *_a, **_kw: [SceneBoundary(0, 2000, 1)]
    )
    monkeypatch.setattr(
        KeyframeExtractor, "extract_keyframe_at_scene_middle", lambda *_a, **_kw: FRAME
    )
    job, _ = JobRepository(sessions_obj).reserve_detection(
        "one", "asset", SceneDetectionRequest(), submitted_by_user_id="fixture-owner"
    )
    with sessions_obj() as db:
        dispatch = db.execute(select(OutboxEvent.event_id)).scalar_one()
    worker._consume(sessions_obj, job, dispatch)
    with sessions_obj() as db:
        durable_frame = db.execute(
            select(Scene.keyframe_asset_id).where(Scene.detection_job_id == job)
        ).scalar_one()
        durable_frame_key = db.get_one(MediaAsset, durable_frame).storage_key
    with sessions_obj.begin() as db:
        failed_job = db.get_one(ProcessingJob, job)
        failed_job.status = "failed"
        failed_job.lease_owner = failed_job.lease_until = None
        failed_job.completed_at = failed_job.started_at
    replacement, _ = JobRepository(sessions_obj).reserve_retry(
        "one",
        "asset",
        SceneRetryRequest(failed_job_id=job),
        submitted_by_user_id="fixture-owner",
    )
    with sessions_obj() as db:
        retry_dispatch = db.execute(
            select(OutboxEvent.event_id).where(OutboxEvent.aggregate_id == replacement)
        ).scalar_one()
    assert worker._consume(sessions_obj, replacement, retry_dispatch)["status"] == "succeeded"
    with sessions_obj() as db:
        assert db.get_one(MediaAsset, old.id).id == old.id
        assert storage.file_exists(old.storage_key)
        assert db.get(MediaAsset, durable_frame) is None
        assert not storage.file_exists(durable_frame_key)
        retry_frame = db.execute(
            select(Scene.keyframe_asset_id).where(Scene.detection_job_id == replacement)
        ).scalar_one()
        assert db.get_one(MediaAsset, retry_frame).asset_role == "keyframe"
        assert db.query(Scene).count() == 2 and db.query(MediaAsset).count() == 3
        assert db.query(KeyframeCleanup).count() == 0


def test_lost_commit_response_preserves_published_bytes(
    seeded: tuple[Session, TestClient, Celery], storage: LocalFilesystemAdapter
) -> None:
    sessions_obj = seeded[0]
    media = scene_media(seeded)
    previous = replace_keyframe(sessions_obj, storage, media, "scene", FRAME)

    def mark_publish(db: Session, ctx: object) -> None:
        if any(isinstance(row, MediaAsset) for row in db.new):
            db.info["publishing"] = True

    def lose_ack(db: Session) -> None:
        if db.info.pop("publishing", False):
            raise RuntimeError("commit acknowledgement lost")

    event.listen(sessions_obj, "after_flush", mark_publish)
    event.listen(sessions_obj, "after_commit", lose_ack)
    try:
        with pytest.raises(RuntimeError, match="acknowledgement lost"):
            replace_keyframe(sessions_obj, storage, media, "scene", FRAME)
    finally:
        event.remove(sessions_obj, "after_commit", lose_ack)
        event.remove(sessions_obj, "after_flush", mark_publish)
    with sessions_obj() as db:
        scene = db.get_one(Scene, "scene")
        assert scene.keyframe_asset_id != previous.id
        asset = db.get_one(MediaAsset, scene.keyframe_asset_id)
        assert storage.retrieve_file(asset.storage_key) == FRAME.image_bytes
        assert db.query(KeyframeCleanup).count() == 0
    assert not storage.file_exists(previous.storage_key)
    assert storage.file_exists(media.storage_key)


@pytest.mark.parametrize("bad_range", [(1000, 2001), (-1, 1000), (1000, 1000), (1500, 1000)])
def test_invalid_scene_batch_fails_before_any_keyframes(
    seeded: tuple[Session, TestClient, Celery],
    monkeypatch: pytest.MonkeyPatch,
    bad_range: tuple[int, int],
) -> None:
    sessions_obj = seeded[0]
    boundaries = [SceneBoundary(0, 1000, 1), SceneBoundary(*bad_range, 1)]
    monkeypatch.setattr(SceneDetector, "detect_scenes", lambda *_a, **_kw: boundaries)
    extracted = []

    def extract(*args: object, **kwargs: object) -> KeyframeResult:
        extracted.append(True)
        return FRAME

    monkeypatch.setattr(KeyframeExtractor, "extract_keyframe_at_scene_middle", extract)
    job, _ = JobRepository(sessions_obj).reserve_detection(
        "one", "asset", SceneDetectionRequest(), submitted_by_user_id="fixture-owner"
    )
    with sessions_obj() as db:
        dispatch = db.execute(select(OutboxEvent.event_id)).scalar_one()
    with pytest.raises(ValueError, match="Invalid scene range"):
        worker.scene_detection_v1.run(job_id=job, event_id=dispatch, version=1)
    assert not extracted
    with sessions_obj() as db:
        failed = db.get_one(ProcessingJob, job)
        assert (failed.status, failed.error, failed.lease_owner) == (
            "failed",
            {"code": "invalid_scene_range"},
            None,
        )
        assert db.get_one(MediaAsset, "asset").duration_ms == 2000
        assert db.query(MediaAsset).count() == 1
        assert db.query(Scene).count() == db.query(KeyframeCleanup).count() == 0


def test_worker_metadata_failure_rolls_back_batch_then_retries(
    seeded: tuple[Session, TestClient, Celery],
    storage: LocalFilesystemAdapter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sessions_obj = seeded[0]
    monkeypatch.setattr(
        SceneDetector,
        "detect_scenes",
        lambda *_a, **_kw: [SceneBoundary(0, 1000, 1), SceneBoundary(1000, 2000, 1)],
    )
    monkeypatch.setattr(
        KeyframeExtractor, "extract_keyframe_at_scene_middle", lambda *_a, **_kw: FRAME
    )
    job, _ = JobRepository(sessions_obj).reserve_detection(
        "one", "asset", SceneDetectionRequest(), submitted_by_user_id="fixture-owner"
    )
    with sessions_obj() as db:
        dispatch = db.execute(select(OutboxEvent.event_id)).scalar_one()
    attempts = []

    def reject_second(mapper: object, conn: object, asset: MediaAsset) -> None:
        attempts.append(asset.storage_key)
        if len(attempts) == 2:
            raise ValueError("injected metadata failure")

    event.listen(MediaAsset, "before_insert", reject_second)
    try:
        with pytest.raises(worker.RetryAnalysis):
            worker._consume(sessions_obj, job, dispatch)
    finally:
        event.remove(MediaAsset, "before_insert", reject_second)
    with sessions_obj() as db:
        assert db.get_one(ProcessingJob, job).status == "retrying"
        assert db.query(MediaAsset).count() == 1
        assert db.query(Scene).count() == db.query(KeyframeCleanup).count() == 0
    assert len(attempts) == 2 and not any(storage.file_exists(key) for key in attempts)
    assert worker._consume(sessions_obj, job, dispatch)["scenes_detected"] == 2
    assert worker._consume(sessions_obj, job, dispatch)["idempotent"] is True
    with sessions_obj() as db:
        keys = list(
            db.scalars(
                select(MediaAsset.storage_key).join(Scene, Scene.keyframe_asset_id == MediaAsset.id)
            )
        )
        assert len(set(keys)) == 2 and set(keys).isdisjoint(attempts)
        assert all(storage.retrieve_file(key) == FRAME.image_bytes for key in keys)
        assert db.query(KeyframeCleanup).count() == 0
