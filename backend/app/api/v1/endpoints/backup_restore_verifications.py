"""BKP-001: Backup restore verification list endpoint."""

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.repositories.backup_restore_verification_repository import (
    BackupRestoreVerificationRepository,
)
from app.schemas.backup_restore import RestoreVerificationResponse

router = APIRouter(prefix="/backup-restore-verifications", tags=["backup-restore-verifications"])


@router.get(
    "",
    response_model=list[RestoreVerificationResponse],
    summary="List restore verifications",
    description="List backup restore verification results for the current workspace.",
)
async def list_restore_verifications(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: str | None = Query(None),
) -> list[RestoreVerificationResponse]:
    """List restore verification results for the workspace."""
    repo = BackupRestoreVerificationRepository(sessions)
    items = repo.list(workspace_id, skip=skip, limit=limit, status=status)
    return [RestoreVerificationResponse.model_validate(i) for i in items]
