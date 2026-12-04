"""Publish immutable keyframes; the database intent is the deletion authority."""

import hashlib
import logging
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import KeyframeCleanup, MediaAsset, Scene, new_uuid, utc_now
from app.services.keyframe_extractor import KeyframeResult
from app.services.storage_adapter import StorageAdapter

logger = logging.getLogger(__name__)


class KeyframePublication:
    def __init__(self, sessions: sessionmaker[Session], storage: StorageAdapter) -> None:
        self.sessions = sessions
        self.storage = storage
        self.staged: list[str] = []
        self.retired: list[str] = []

    def stage(self, media: MediaAsset, frame: KeyframeResult) -> MediaAsset:
        if frame.format not in {"png", "jpeg"} or not frame.image_bytes:
            raise ValueError("Expected a non-empty JPEG or PNG keyframe")
        asset_id = new_uuid()
        ext = "jpg" if frame.format == "jpeg" else "png"
        key = f"workspaces/{media.workspace_id}/sources/{media.source_id}/frames/{asset_id}.{ext}"
        with self.sessions.begin() as db:
            db.add(KeyframeCleanup(storage_key=key, created_at=utc_now()))
        self.staged.append(key)
        self.storage.store_file(key, frame.image_bytes)
        return MediaAsset(
            id=asset_id,
            asset_role="keyframe",
            source_id=media.source_id,
            workspace_id=media.workspace_id,
            storage_key=key,
            checksum=hashlib.sha256(frame.image_bytes).hexdigest(),
            container=frame.format,
            video_codec=frame.format,
            duration_ms=0,
            width=frame.width,
            height=frame.height,
            validation_status="validated",
        )

    def attach(self, db: Session, scene: Scene, asset: MediaAsset) -> None:
        # Compete for the intent, never publish a key already claimed for cleanup.
        if not _claim_intent(db, asset.storage_key):
            raise RuntimeError("Keyframe cleanup intent missing")
        db.add(asset)
        db.flush()
        scene.keyframe_asset_id = asset.id
        db.add(scene)

    def retire(self, db: Session, media: MediaAsset, old_id: str) -> None:
        # Only retire an owned derived asset after its last scene reference is gone.
        old = db.get(MediaAsset, old_id, with_for_update=True)
        if (
            old is None
            or old.asset_role != "keyframe"
            or old.source_id != media.source_id
            or old.workspace_id != media.workspace_id
            or old.storage_key == media.storage_key
            or db.scalar(
                select(Scene.id)
                .where((Scene.keyframe_asset_id == old_id) | (Scene.media_asset_id == old_id))
                .limit(1)
            )
            is not None
        ):
            return
        db.delete(old)
        db.add(KeyframeCleanup(storage_key=old.storage_key, created_at=utc_now()))
        self.retired.append(old.storage_key)

    def cleanup(self, keys: list[str]) -> None:
        for key in keys:
            try:
                with self.sessions.begin() as db:
                    # DELETE (not a snapshot read) waits for an uncertain publication
                    # commit. A committed new frame no longer has an intent to claim.
                    if (
                        _claim_intent(db, key)
                        and db.scalar(
                            select(MediaAsset.id).where(MediaAsset.storage_key == key).limit(1)
                        )
                        is None
                    ):
                        self.storage.delete_file(key)  # False means already absent.
            except Exception:
                # Rollback preserves the intent, including if delete_file partially succeeded.
                logger.exception("Keyframe cleanup deferred for %s", key)


def _claim_intent(db: Session, key: str) -> bool:
    return (
        db.scalar(
            delete(KeyframeCleanup)
            .where(KeyframeCleanup.storage_key == key)
            .returning(KeyframeCleanup.storage_key)
        )
        is not None
    )


@contextmanager
def publication(
    sessions: sessionmaker[Session], storage: StorageAdapter
) -> Iterator[KeyframePublication]:
    batch = KeyframePublication(sessions, storage)
    try:
        yield batch
    except BaseException:
        batch.cleanup(batch.staged + batch.retired)
        raise
    else:
        batch.cleanup(batch.retired)


def replace_keyframe(
    sessions: sessionmaker[Session],
    storage: StorageAdapter,
    media: MediaAsset,
    scene_id: str,
    frame: KeyframeResult,
) -> MediaAsset:
    """Replace one scene's frame; return loaded scalar metadata detached from the session."""
    with publication(sessions, storage) as batch:
        asset = batch.stage(media, frame)
        with sessions.begin() as db:
            # SQLite ignores FOR UPDATE; serialize before reading the previous link.
            if db.get_bind().dialect.name == "sqlite":
                db.connection().exec_driver_sql("BEGIN IMMEDIATE")
            scene = db.get(Scene, scene_id, with_for_update=True)
            if scene is None or scene.media_asset_id != media.id:
                raise ValueError("Scene not found for media asset")
            old_id = scene.keyframe_asset_id
            batch.attach(db, scene, asset)
            db.flush()
            if old_id is not None:
                batch.retire(db, media, old_id)
            db.refresh(asset)
            db.expunge(asset)
    return asset
