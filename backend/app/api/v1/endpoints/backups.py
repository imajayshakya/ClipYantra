"""BKP-001: Backup endpoints.

Routes:
  POST   /api/v1/backups              - Trigger a full backup
  GET    /api/v1/backups              - List backups (workspace-scoped)
  GET    /api/v1/backups/{id}         - Get backup detail
  POST   /api/v1/backups/{id}/restore - Initiate restore
  GET    /api/v1/backups/status       - Backup status summary + failures
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.repositories.backup_repository import BackupRepository
from app.repositories.backup_restore_verification_repository import (
    BackupRestoreVerificationRepository,
)
from app.schemas.backup import (
    BackupCreate,
    BackupListResponse,
    BackupResponse,
    BackupStatusSummary,
)
from app.schemas.backup_restore import RestoreRequest, RestoreResponse
from app.services.backup_alerting_service import BackupAlertingService
from app.services.backup_restore_service import BackupRestoreService
from app.services.backup_service import BackupService
from app.services.backup_verification_service import BackupVerificationService

router = APIRouter(prefix="/backups", tags=["backups"])


def _backup_service(sessions: Any) -> BackupService:
    return BackupService(session_factory=sessions)


def _restore_service(sessions: Any) -> BackupRestoreService:
    return BackupRestoreService(session_factory=sessions)


def _verification_service(sessions: Any) -> BackupVerificationService:
    return BackupVerificationService(session_factory=sessions)


def _alerting_service(sessions: Any) -> BackupAlertingService:
    return BackupAlertingService(session_factory=sessions)


@router.post(
    "",
    response_model=BackupResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Trigger a backup",
    description="Trigger a full backup (DB + media + config) and receive a backup job record.",
)
async def create_backup(
    request: BackupCreate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> BackupResponse:
    """Trigger a new backup job."""
    svc = _backup_service(sessions)
    result = svc.create_backup(
        workspace_id=workspace_id,
        backup_type=request.backup_type,
        retention_policy_id=(
            str(request.retention_policy_id) if request.retention_policy_id else None
        ),
    )

    repo = BackupRepository(sessions)
    backup = repo.get(UUID(result["backup_id"]), workspace_id=workspace_id)
    if backup is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Backup record not found after creation",
        )
    return BackupResponse.model_validate(backup)


@router.get(
    "",
    response_model=BackupListResponse,
    summary="List backups",
    description="List backups for the current workspace with optional filters and pagination.",
)
async def list_backups(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    backup_type: str | None = Query(None),
    status: str | None = Query(None),
    created_from: datetime | None = Query(None),
    created_to: datetime | None = Query(None),
) -> BackupListResponse:
    """List backups for the workspace."""
    repo = BackupRepository(sessions)
    items = repo.list(
        workspace_id,
        skip=skip,
        limit=limit,
        backup_type=backup_type,
        status=status,
        created_from=created_from,
        created_to=created_to,
    )
    total = repo.count(
        workspace_id,
        backup_type=backup_type,
        status=status,
        created_from=created_from,
        created_to=created_to,
    )
    return BackupListResponse(
        items=[BackupResponse.model_validate(i) for i in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/status",
    response_model=BackupStatusSummary,
    summary="Backup status summary",
    description="Get backup status summary including failures visible via this endpoint.",
)
async def backup_status(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> BackupStatusSummary:
    """Get backup status summary for the workspace."""
    repo = BackupRepository(sessions)
    items = repo.list(workspace_id, skip=0, limit=1000)
    success = sum(1 for i in items if i.status == "success")
    failed = sum(1 for i in items if i.status == "failed")
    pending = sum(1 for i in items if i.status == "pending")
    running = sum(1 for i in items if i.status == "running")
    latest_success = None
    for i in sorted(items, key=lambda x: x.created_at, reverse=True):
        if i.status == "success":
            latest_success = i.completed_at or i.created_at
            break
    return BackupStatusSummary(
        total=len(items),
        success=success,
        failed=failed,
        pending=pending,
        running=running,
        latest_success_at=latest_success,
    )


@router.get(
    "/{backup_id}",
    response_model=BackupResponse,
    summary="Get backup detail",
    description="Get a single backup record by ID (workspace-scoped).",
)
async def get_backup(
    backup_id: UUID,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> BackupResponse:
    """Get backup detail by ID."""
    repo = BackupRepository(sessions)
    backup = repo.get(backup_id, workspace_id=workspace_id)
    if backup is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Backup {backup_id} not found",
        )
    return BackupResponse.model_validate(backup)


@router.post(
    "/{backup_id}/restore",
    response_model=RestoreResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Initiate restore",
    description="Initiate server-side DB/media restore for the given backup.",
)
async def restore_backup(
    backup_id: UUID,
    request: RestoreRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> RestoreResponse:
    """Initiate restore for a backup by ID."""
    if str(request.backup_id) != str(backup_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="backup_id in body does not match path",
        )
    svc = _restore_service(sessions)
    try:
        result = svc.initiate_restore(
            workspace_id=workspace_id,
            backup_id=backup_id,
            restore_media=request.restore_media,
            restore_config=request.restore_config,
        )
    except ValueError as exc:
        detail = str(exc)
        if "not in workspace" in detail:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
        if "not found" in detail:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
        if "not in a restorable state" in detail:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
    return RestoreResponse.model_validate(result)
