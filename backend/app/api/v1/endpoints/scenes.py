"""ING-004: Scene detection API endpoints."""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_current_principal, get_current_workspace_id, get_db_session
from app.services.auth import AuthPrincipal
from app.core.config import Settings, get_settings
from app.db.job_repository import JobRepository, RetryConflict, RetryTargetNotFound
from app.db.models import MediaAsset, Scene
from app.db.scene_rights import SceneRightsBlocked, check_scene_rights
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
from app.services.keyframe_extractor import create_keyframe_extractor
from app.services.keyframe_links import (
    keyframe_url,
    local_frame_path,
    local_signing_key,
    verify_signature,
)
from app.services.keyframe_persistence import replace_keyframe
from app.services.storage_adapter import (
    LocalFilesystemAdapter,
    StorageAdapter,
    StorageConfig,
    create_storage_adapter,
)

router = APIRouter(prefix="/sources/{media_asset_id}/scenes", tags=["scenes"])


def get_source_repo(db_factory = Depends(get_db_session)) -> SourceRepository:
    return SourceRepository(db_factory)


def get_job_repo(db_factory=Depends(get_db_session)) -> JobRepository:
    return JobRepository(db_factory)


def get_media_asset_or_404(
    media_asset_id: str,
    workspace_id: str,
    repo: SourceRepository,
) -> MediaAsset:
    media_asset = repo.get_media_asset(media_asset_id)
    if (
        media_asset is None
        or media_asset.workspace_id != workspace_id
        or media_asset.asset_role != "original"
    ):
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
    principal: AuthPrincipal = Depends(get_current_principal),
    repo: SourceRepository = Depends(get_source_repo),
    jobs: JobRepository = Depends(get_job_repo),
):
    """Return the original submission receipt; poll /detection for current status."""
    get_media_asset_or_404(media_asset_id, workspace_id, repo)
    try:
        job_id, idempotency_key = jobs.reserve_detection(
            workspace_id, media_asset_id, request, submitted_by_user_id=principal.user_id
        )
    except SceneRightsBlocked as exc:
        raise HTTPException(403, str(exc)) from None
    return SceneDetectionResponse(
        job_id=job_id,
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
    principal: AuthPrincipal = Depends(get_current_principal),
    repo: SourceRepository = Depends(get_source_repo),
    jobs: JobRepository = Depends(get_job_repo),
):
    """Get the status of a scene detection job."""
    get_media_asset_or_404(media_asset_id, workspace_id, repo)
    durable = jobs.detection_status(
        workspace_id, media_asset_id, job_id, submitted_by_user_id=principal.user_id
    )
    if durable is not None:
        return durable

    # Pre-durable detection and retry receipts are stored by Celery only.
    if jobs.has_durable_job(job_id):
        raise HTTPException(status_code=404, detail="Scene detection job not found")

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
    principal: AuthPrincipal = Depends(get_current_principal),
    repo: SourceRepository = Depends(get_source_repo),
    jobs: JobRepository = Depends(get_job_repo),
):
    """Return the submission receipt for the failed job's single durable successor."""
    get_media_asset_or_404(media_asset_id, workspace_id, repo)
    try:
        job_id, idempotency_key = jobs.reserve_retry(
            workspace_id, media_asset_id, request, submitted_by_user_id=principal.user_id
        )
    except SceneRightsBlocked as exc:
        raise HTTPException(403, str(exc)) from None
    except RetryTargetNotFound:
        raise HTTPException(404, "Scene detection job not found") from None
    except RetryConflict as exc:
        raise HTTPException(409, str(exc)) from None
    return SceneDetectionResponse(
        job_id=job_id,
        status="queued",
        idempotency_key=idempotency_key,
    )


def _storage(settings: Settings) -> StorageAdapter:
    return create_storage_adapter(
        StorageConfig(backend=settings.storage_backend, local_root=settings.storage_local_root)
    )


def _scene(repo: SourceRepository, media: MediaAsset, scene_id: str) -> Scene:
    scene = repo.get_scene(scene_id)
    if scene is None or scene.media_asset_id != media.id:
        raise HTTPException(404, "Scene not found")
    return scene


def _response(
    settings: Settings,
    storage: StorageAdapter,
    media: MediaAsset,
    scene: Scene,
    frame: MediaAsset | None,
) -> SceneResponse:
    return SceneResponse(
        scene_id=scene.id,
        media_asset_id=media.id,
        start_ms=scene.start_ms,
        end_ms=scene.end_ms,
        keyframe_asset_id=scene.keyframe_asset_id,
        keyframe_url=keyframe_url(settings, storage, media, scene, frame) if frame else None,
        labels=scene.labels,
        created_at=scene.created_at,
        updated_at=scene.updated_at,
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
    principal: AuthPrincipal = Depends(get_current_principal),
    repo: SourceRepository = Depends(get_source_repo),
):
    """List scenes with pagination."""
    media = get_media_asset_or_404(media_asset_id, workspace_id, repo)
    scenes, total = repo.list_scenes(media_asset_id, page=page, page_size=page_size)
    settings = get_settings()
    storage = _storage(settings)
    scene_responses = [
        _response(
            settings,
            storage,
            media,
            scene,
            repo.get_media_asset(scene.keyframe_asset_id) if scene.keyframe_asset_id else None,
        )
        for scene in scenes
    ]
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
    principal: AuthPrincipal = Depends(get_current_principal),
    repo: SourceRepository = Depends(get_source_repo),
):
    """Get a single scene by ID."""
    media = get_media_asset_or_404(media_asset_id, workspace_id, repo)
    scene = _scene(repo, media, scene_id)
    settings = get_settings()
    frame = repo.get_media_asset(scene.keyframe_asset_id) if scene.keyframe_asset_id else None
    return _response(settings, _storage(settings), media, scene, frame)


@router.get(
    "/{scene_id}/keyframes/{frame_id}", response_class=Response, summary="Download a local keyframe"
)
def download_keyframe(
    media_asset_id: str,
    scene_id: str,
    frame_id: str,
    expires: int,
    sig: str,
    workspace_id: str = Depends(get_current_workspace_id),
    principal: AuthPrincipal = Depends(get_current_principal),
    repo: SourceRepository = Depends(get_source_repo),
) -> Response:
    settings = get_settings()
    if settings.storage_backend != "local":
        raise HTTPException(404, "Keyframe not found")
    verify_signature(settings, workspace_id, media_asset_id, scene_id, frame_id, expires, sig)
    media = get_media_asset_or_404(media_asset_id, workspace_id, repo)
    scene = _scene(repo, media, scene_id)
    frame = repo.get_media_asset(frame_id)
    storage = _storage(settings)
    if frame is None or not isinstance(storage, LocalFilesystemAdapter):
        raise HTTPException(404, "Keyframe not found")
    path = local_frame_path(storage, media, scene, frame)
    if path is None:
        raise HTTPException(404, "Keyframe not found")
    try:
        content = path.read_bytes()
    except OSError:
        raise HTTPException(404, "Keyframe not found") from None
    return Response(
        content,
        media_type=f"image/{frame.container}",
        headers={
            "Cache-Control": "private, no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
        },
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
    principal: AuthPrincipal = Depends(get_current_principal),
    repo: SourceRepository = Depends(get_source_repo),
    sessions: sessionmaker[Session] = Depends(get_db_session),
):
    media = get_media_asset_or_404(media_asset_id, workspace_id, repo)
    scene = _scene(repo, media, scene_id)
    try:
        with sessions() as db:
            check_scene_rights(db, workspace_id, media_asset_id)
    except SceneRightsBlocked as exc:
        raise HTTPException(403, str(exc)) from None
    settings = get_settings()
    storage = _storage(settings)
    if isinstance(storage, LocalFilesystemAdapter):
        local_signing_key(settings)  # Refuse before mutating storage or metadata.
    try:
        frame = create_keyframe_extractor().extract_keyframe_at_scene_middle(
            Path(storage.get_file_path(media.storage_key)),
            scene.start_ms,
            scene.end_ms,
            format=request.keyframe_format,
            quality=request.keyframe_quality,
        )
        replacement = replace_keyframe(sessions, storage, media, scene_id, frame)
    except (OSError, RuntimeError, ValueError):
        raise HTTPException(500, "Keyframe replacement failed") from None
    current = _scene(repo, media, scene_id)
    if current.keyframe_asset_id != replacement.id:
        raise HTTPException(409, "Keyframe changed; reload the scene")
    return _response(settings, storage, media, current, replacement)
