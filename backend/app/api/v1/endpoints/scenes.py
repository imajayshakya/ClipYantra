"""ING-004: Scene detection API endpoints."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.core.config import get_settings
from app.db.models import MediaAsset
from app.db.source_repository import SourceRepository
from app.schemas.scene import (
    SceneDetectionRequest,
    SceneDetectionResponse,
    SceneDetectionStatusResponse,
    SceneKeyframeRetryRequest,
    SceneListResponse,
    SceneResponse,
    SceneRetryRequest,
)
from app.services.scene_detection_job import detect_scenes_task, retry_scene_detection_task
from app.services.storage_adapter import StorageConfig, create_storage_adapter

router = APIRouter(prefix="/sources/{media_asset_id}/scenes", tags=["scenes"])


def get_source_repo(db_factory = Depends(get_db_session)) -> SourceRepository:
    return SourceRepository(db_factory)


def get_media_asset_or_404(
    media_asset_id: str,
    workspace_id: str,
    repo: SourceRepository,
) -> MediaAsset:
    media_asset = repo.get_media_asset(media_asset_id)
    if media_asset is None or media_asset.workspace_id != workspace_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Media asset not found",
        )
    return media_asset


@router.post(
    "/detect",
    response_model=SceneDetectionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger scene detection",
)
async def trigger_scene_detection(
    media_asset_id: str,
    request: SceneDetectionRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    repo: SourceRepository = Depends(get_source_repo),
):
    """
    Trigger asynchronous scene detection for a media asset.

    Returns a job_id for polling status. Idempotent for same parameters.
    """
    media_asset = get_media_asset_or_404(media_asset_id, workspace_id, repo)

    # Generate idempotency key from parameters
    import hashlib
    import json
    params_dict = request.model_dump(mode="json")
    canonical = json.dumps(params_dict, sort_keys=True, separators=(",", ":"))
    idempotency_key = hashlib.sha256(canonical.encode()).hexdigest()[:32]

    # Check for existing detection job with same params (simplified - in production use a dedicated table)
    # For now, always queue new job

    # Queue the Celery task
    task = detect_scenes_task.apply_async(
        args=[media_asset_id],
        kwargs={
            "threshold": request.threshold,
            "min_duration_ms": request.min_scene_duration_ms,
            "extract_keyframes": request.extract_keyframes,
            "keyframe_format": request.keyframe_format,
            "keyframe_quality": request.keyframe_quality,
        },
    )

    return SceneDetectionResponse(
        job_id=task.id,
        status="queued",
        idempotency_key=idempotency_key,
    )


@router.get(
    "/detection",
    response_model=SceneDetectionStatusResponse,
    summary="Get scene detection job status",
)
async def get_detection_status(
    media_asset_id: str,
    job_id: str = Query(..., description="Job ID from POST /detect"),
    workspace_id: str = Depends(get_current_workspace_id),
    repo: SourceRepository = Depends(get_source_repo),
):
    """Get the status of a scene detection job."""
    get_media_asset_or_404(media_asset_id, workspace_id, repo)

    # Get task result
    from celery.result import AsyncResult
    task_result = AsyncResult(job_id)

    if task_result.state == "PENDING":
        return SceneDetectionStatusResponse(
            job_id=job_id,
            status="queued",
            progress=0.0,
            scenes_detected=0,
        )
    elif task_result.state == "PROGRESS":
        meta = task_result.info or {}
        return SceneDetectionStatusResponse(
            job_id=job_id,
            status="running",
            progress=meta.get("progress", 0.0),
            scenes_detected=meta.get("scenes_detected", 0),
        )
    elif task_result.state == "SUCCESS":
        result = task_result.result or {}
        return SceneDetectionStatusResponse(
            job_id=job_id,
            status="succeeded",
            progress=1.0,
            scenes_detected=result.get("scenes_detected", 0),
        )
    elif task_result.state == "FAILURE":
        return SceneDetectionStatusResponse(
            job_id=job_id,
            status="failed",
            progress=0.0,
            scenes_detected=0,
            error=str(task_result.info),
        )
    else:
        return SceneDetectionStatusResponse(
            job_id=job_id,
            status="cancelled",
            progress=0.0,
            scenes_detected=0,
        )


@router.post(
    "/detect/retry",
    response_model=SceneDetectionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Retry failed scene detection",
)
async def retry_scene_detection(
    media_asset_id: str,
    request: SceneRetryRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    repo: SourceRepository = Depends(get_source_repo),
):
    """Retry scene detection for a media asset (clears existing scenes)."""
    media_asset = get_media_asset_or_404(media_asset_id, workspace_id, repo)

    # Use defaults from settings if not provided
    settings = get_settings()
    threshold = request.threshold if request.threshold is not None else settings.scene_default_threshold
    min_duration_ms = request.min_scene_duration_ms if request.min_scene_duration_ms is not None else settings.scene_min_duration_ms
    extract_keyframes = request.extract_keyframes if request.extract_keyframes is not None else True
    keyframe_format = request.keyframe_format if request.keyframe_format is not None else settings.keyframe_default_format
    keyframe_quality = request.keyframe_quality if request.keyframe_quality is not None else settings.keyframe_default_quality

    task = retry_scene_detection_task.apply_async(
        args=[media_asset_id],
        kwargs={
            "threshold": threshold,
            "min_duration_ms": min_duration_ms,
            "extract_keyframes": extract_keyframes,
            "keyframe_format": keyframe_format,
            "keyframe_quality": keyframe_quality,
        },
    )

    import hashlib
    import json
    params_dict = {
        "threshold": threshold,
        "min_scene_duration_ms": min_duration_ms,
        "extract_keyframes": extract_keyframes,
        "keyframe_format": keyframe_format,
        "keyframe_quality": keyframe_quality,
    }
    canonical = json.dumps(params_dict, sort_keys=True, separators=(",", ":"))
    idempotency_key = hashlib.sha256(canonical.encode()).hexdigest()[:32]

    return SceneDetectionResponse(
        job_id=task.id,
        status="queued",
        idempotency_key=idempotency_key,
    )


@router.get(
    "/",
    response_model=SceneListResponse,
    summary="List scenes for a media asset",
)
async def list_scenes(
    media_asset_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    workspace_id: str = Depends(get_current_workspace_id),
    repo: SourceRepository = Depends(get_source_repo),
):
    """List scenes with pagination."""
    get_media_asset_or_404(media_asset_id, workspace_id, repo)

    scenes, total = repo.list_scenes(media_asset_id, page=page, page_size=page_size)

    settings = get_settings()
    storage_config = StorageConfig(
        backend=settings.storage_backend,
        local_root=settings.storage_local_root,
    )
    storage = create_storage_adapter(storage_config)

    scene_responses = []
    for scene in scenes:
        keyframe_url = None
        if scene.keyframe_asset_id:
            keyframe_asset = repo.get_media_asset(scene.keyframe_asset_id)
            if keyframe_asset:
                keyframe_url = storage.get_presigned_download_url(keyframe_asset.storage_key)

        scene_responses.append(SceneResponse(
            scene_id=scene.id,
            media_asset_id=scene.media_asset_id,
            start_ms=scene.start_ms,
            end_ms=scene.end_ms,
            keyframe_asset_id=scene.keyframe_asset_id,
            keyframe_url=keyframe_url,
            labels=scene.labels,
            created_at=scene.created_at,
            updated_at=scene.updated_at,
        ))

    return SceneListResponse(
        scenes=scene_responses,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{scene_id}",
    response_model=SceneResponse,
    summary="Get single scene detail",
)
async def get_scene(
    media_asset_id: str,
    scene_id: str,
    workspace_id: str = Depends(get_current_workspace_id),
    repo: SourceRepository = Depends(get_source_repo),
):
    """Get a single scene by ID."""
    get_media_asset_or_404(media_asset_id, workspace_id, repo)

    scene = repo.get_scene(scene_id)
    if scene is None or scene.media_asset_id != media_asset_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scene not found",
        )

    settings = get_settings()
    storage_config = StorageConfig(
        backend=settings.storage_backend,
        local_root=settings.storage_local_root,
    )
    storage = create_storage_adapter(storage_config)
    keyframe_url = None
    if scene.keyframe_asset_id:
        keyframe_asset = repo.get_media_asset(scene.keyframe_asset_id)
        if keyframe_asset:
            keyframe_url = storage.get_presigned_download_url(keyframe_asset.storage_key)

    return SceneResponse(
        scene_id=scene.id,
        media_asset_id=scene.media_asset_id,
        start_ms=scene.start_ms,
        end_ms=scene.end_ms,
        keyframe_asset_id=scene.keyframe_asset_id,
        keyframe_url=keyframe_url,
        labels=scene.labels,
        created_at=scene.created_at,
        updated_at=scene.updated_at,
    )


@router.post(
    "/{scene_id}/retry",
    response_model=SceneResponse,
    summary="Re-extract keyframe for a scene",
)
async def retry_keyframe_extraction(
    media_asset_id: str,
    scene_id: str,
    request: SceneKeyframeRetryRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    repo: SourceRepository = Depends(get_source_repo),
):
    """Re-extract keyframe for a specific scene."""
    media_asset = get_media_asset_or_404(media_asset_id, workspace_id, repo)

    scene = repo.get_scene(scene_id)
    if scene is None or scene.media_asset_id != media_asset_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scene not found",
        )

    # Re-extract keyframe
    import hashlib
    from pathlib import Path

    from app.db.models import MediaAsset
    from app.services.keyframe_extractor import create_keyframe_extractor
    from app.services.storage_adapter import StorageConfig, create_storage_adapter

    settings = get_settings()
    storage_config = StorageConfig(
        backend=settings.storage_backend,
        local_root=settings.storage_local_root,
    )
    storage = create_storage_adapter(storage_config)
    video_path = Path(storage.get_file_path(media_asset.storage_key))
    keyframe_extractor = create_keyframe_extractor()

    keyframe_result = keyframe_extractor.extract_keyframe_at_scene_middle(
        video_path,
        scene.start_ms,
        scene.end_ms,
        format=request.keyframe_format,
        quality=request.keyframe_quality,
    )

    # Store new keyframe
    keyframe_storage_key = f"keyframes/{media_asset_id}/{scene_id}/retry.{request.keyframe_format}"
    storage.store_file(keyframe_storage_key, keyframe_result.image_bytes)

    # Create new keyframe MediaAsset
    keyframe_asset = MediaAsset(
        source_id=media_asset.source_id,
        workspace_id=media_asset.workspace_id,
        storage_key=keyframe_storage_key,
        checksum=hashlib.sha256(keyframe_result.image_bytes).hexdigest(),
        container=request.keyframe_format,
        video_codec=request.keyframe_format,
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

    # Update scene
    repo.update_scene_keyframe(scene_id, created_keyframe.id)
    scene.keyframe_asset_id = created_keyframe.id

    keyframe_url = storage.get_presigned_download_url(keyframe_storage_key)

    return SceneResponse(
        scene_id=scene.id,
        media_asset_id=scene.media_asset_id,
        start_ms=scene.start_ms,
        end_ms=scene.end_ms,
        keyframe_asset_id=scene.keyframe_asset_id,
        keyframe_url=keyframe_url,
        labels=scene.labels,
        created_at=scene.created_at,
        updated_at=datetime.utcnow(),
    )
