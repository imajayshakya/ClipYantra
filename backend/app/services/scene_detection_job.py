"""ING-004: Scene detection Celery task with progress events."""

import hashlib
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

from celery import shared_task

from app.core.config import get_settings
from app.db.models import MediaAsset, Scene
from app.db.session import get_sync_engine
from app.db.source_repository import SourceRepository
from app.services.keyframe_extractor import create_keyframe_extractor
from app.services.scene_detector import create_scene_detector
from app.services.storage_adapter import StorageConfig, create_storage_adapter

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SceneDetectionParams:
    """Parameters for scene detection job."""
    threshold: float
    min_duration_ms: int
    extract_keyframes: bool
    keyframe_format: Literal["jpeg", "png"]
    keyframe_quality: int

    def to_hash(self) -> str:
        """Generate deterministic hash for idempotency."""
        payload = {
            "threshold": self.threshold,
            "min_duration_ms": self.min_duration_ms,
            "extract_keyframes": self.extract_keyframes,
            "keyframe_format": self.keyframe_format,
            "keyframe_quality": self.keyframe_quality,
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode()).hexdigest()[:32]


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def detect_scenes_task(
    self,
    media_asset_id: str,
    threshold: float | None = None,
    min_duration_ms: int | None = None,
    extract_keyframes: bool = True,
    keyframe_format: Literal["jpeg", "png"] | None = None,
    keyframe_quality: int | None = None,
) -> dict[str, Any]:
    """
    Celery task for scene detection.
    
    Progress updates: 0% (started), 25% (detection), 50% (keyframes), 75% (storage), 100% (complete)
    
    Args:
        media_asset_id: MediaAsset ID to process
        threshold: Scene detection threshold (0.1-1.0)
        min_duration_ms: Minimum scene duration in milliseconds
        extract_keyframes: Whether to extract keyframes
        keyframe_format: 'jpeg' or 'png'
        keyframe_quality: Quality parameter
        
    Returns:
        Dict with job status and results
    """
    settings = get_settings()

    # Use defaults from settings if not provided
    if threshold is None:
        threshold = settings.scene_default_threshold
    if min_duration_ms is None:
        min_duration_ms = settings.scene_min_duration_ms
    if keyframe_format is None:
        keyframe_format = settings.keyframe_default_format  # type: ignore[assignment]
    if keyframe_quality is None:
        keyframe_quality = settings.keyframe_default_quality

    params = SceneDetectionParams(
        threshold=threshold,
        min_duration_ms=min_duration_ms,
        extract_keyframes=extract_keyframes,
        keyframe_format=keyframe_format,  # type: ignore[arg-type]
        keyframe_quality=keyframe_quality,
    )
    params_hash = params.to_hash()

    engine = get_sync_engine()
    repo = SourceRepository(engine)
    settings = get_settings()
    storage_config = StorageConfig(
        backend=settings.storage_backend,
        local_root=settings.storage_local_root,
    )
    storage = create_storage_adapter(storage_config)
    scene_detector = create_scene_detector()
    keyframe_extractor = create_keyframe_extractor()

    job_id = self.request.id

    try:
        # Get media asset
        media_asset = repo.get_media_asset(media_asset_id)
        if media_asset is None:
            raise ValueError(f"MediaAsset {media_asset_id} not found")

        # Check for existing detection with same params (idempotency)
        existing_scenes = repo.get_scenes_by_detection_job(job_id)
        if existing_scenes:
            logger.info(f"Scene detection already completed for job {job_id}")
            return {
                "status": "succeeded",
                "job_id": job_id,
                "scenes_detected": len(existing_scenes),
                "idempotent": True,
            }

        # Also check for scenes with same params hash on this media asset
        # (need to add this check - for now we'll proceed)

        # Get video file from storage
        video_path = Path(storage.get_file_path(media_asset.storage_key))
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        # Update job progress - 0% started
        self.update_state(
            state="PROGRESS",
            meta={"progress": 0.0, "stage": "started", "scenes_detected": 0}
        )

        # Step 1: Detect scenes (25%)
        logger.info(f"Starting scene detection for {media_asset_id}")
        scene_boundaries = scene_detector.detect_scenes(
            video_path,
            threshold=params.threshold,
            min_duration_ms=params.min_duration_ms,
        )

        self.update_state(
            state="PROGRESS",
            meta={"progress": 0.25, "stage": "detection_complete", "scenes_detected": len(scene_boundaries)}
        )

        # Step 2: Extract keyframes if requested (50%)
        keyframe_assets = []
        if params.extract_keyframes and scene_boundaries:
            for i, boundary in enumerate(scene_boundaries):
                try:
                    # Extract at scene middle
                    keyframe_result = keyframe_extractor.extract_keyframe_at_scene_middle(
                        video_path,
                        boundary.start_ms,
                        boundary.end_ms,
                        format=params.keyframe_format,  # type: ignore[arg-type]
                        quality=params.keyframe_quality,
                    )

                    # Store keyframe as a new MediaAsset
                    keyframe_storage_key = f"keyframes/{media_asset_id}/{job_id}/scene_{i}.{params.keyframe_format}"
                    storage.store_file(keyframe_storage_key, keyframe_result.image_bytes)

                    # Create MediaAsset record for keyframe
                    keyframe_asset = MediaAsset(
                        source_id=media_asset.source_id,
                        workspace_id=media_asset.workspace_id,
                        storage_key=keyframe_storage_key,
                        checksum=hashlib.sha256(keyframe_result.image_bytes).hexdigest(),
                        container=params.keyframe_format,
                        video_codec=params.keyframe_format,
                        audio_codec=None,
                        duration_ms=0,
                        width=keyframe_result.width,
                        height=keyframe_result.height,
                        bitrate=None,
                        fps=None,
                        audio_channels=None,
                        sample_rate=None,
                        validation_status="validated",
                    )
                    created_keyframe = repo.create_media_asset(keyframe_asset)
                    keyframe_assets.append((boundary, created_keyframe))

                    # Update progress
                    progress = 0.25 + 0.25 * (i + 1) / len(scene_boundaries)
                    self.update_state(
                        state="PROGRESS",
                        meta={"progress": progress, "stage": "keyframes", "scenes_detected": len(scene_boundaries)}
                    )
                except Exception as e:
                    logger.warning(f"Failed to extract keyframe for scene {i}: {e}")
                    # Type: ignore because boundary is SceneBoundary, None is used as placeholder
                    keyframe_assets.append((boundary, None))  # type: ignore[arg-type]

        # Step 3: Create Scene records (75%)
        self.update_state(
            state="PROGRESS",
            meta={"progress": 0.75, "stage": "saving_scenes", "scenes_detected": len(scene_boundaries)}
        )

        created_scenes = []
        for i, boundary in enumerate(scene_boundaries):
            keyframe_asset_id = None
            if keyframe_assets and i < len(keyframe_assets):
                keyframe_asset_id = keyframe_assets[i][1].id if keyframe_assets[i][1] else None

            scene = Scene(
                media_asset_id=media_asset_id,
                start_ms=boundary.start_ms,
                end_ms=boundary.end_ms,
                keyframe_asset_id=keyframe_asset_id,
                labels={},
                detection_job_id=job_id,
            )
            created_scene = repo.create_scene(scene)
            created_scenes.append(created_scene)

        # Step 4: Complete (100%)
        self.update_state(
            state="PROGRESS",
            meta={"progress": 1.0, "stage": "complete", "scenes_detected": len(created_scenes)}
        )

        logger.info(f"Scene detection completed for {media_asset_id}: {len(created_scenes)} scenes")

        return {
            "status": "succeeded",
            "job_id": job_id,
            "scenes_detected": len(created_scenes),
            "idempotent": False,
        }

    except Exception as exc:
        logger.error(f"Scene detection failed for {media_asset_id}: {exc}")
        # Retry on transient failures
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc)

        self.update_state(
            state="FAILURE",
            meta={"progress": 0.0, "stage": "failed", "error": str(exc), "scenes_detected": 0}
        )
        raise


@shared_task(bind=True)
def retry_scene_detection_task(
    self,
    media_asset_id: str,
    threshold: float | None = None,
    min_duration_ms: int | None = None,
    extract_keyframes: bool = True,
    keyframe_format: Literal["jpeg", "png"] | None = None,
    keyframe_quality: int | None = None,
) -> dict[str, Any]:
    """
    Retry scene detection for a media asset.
    Deletes existing scenes for the asset first.
    """
    engine = get_sync_engine()
    repo = SourceRepository(engine)

    # Delete existing scenes
    deleted_count = repo.delete_scenes_for_media_asset(media_asset_id)
    logger.info(f"Deleted {deleted_count} existing scenes for retry")

    # Run fresh detection
    result = detect_scenes_task.apply_async(
        args=[media_asset_id],
        kwargs={
            "threshold": threshold,
            "min_duration_ms": min_duration_ms,
            "extract_keyframes": extract_keyframes,
            "keyframe_format": keyframe_format,
            "keyframe_quality": keyframe_quality,
        },
    ).get()
    return cast(dict[str, Any], result)  # type: ignore[return-value]
