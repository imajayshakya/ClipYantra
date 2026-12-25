"""BKP-001: Backup retention policy CRUD endpoints."""

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.repositories.backup_retention_policy_repository import (
    BackupRetentionPolicyRepository,
)
from app.schemas.backup_retention import (
    BackupRetentionPolicyCreate,
    BackupRetentionPolicyResponse,
    BackupRetentionPolicyUpdate,
)
from app.services.backup_retention_service import BackupRetentionService

router = APIRouter(prefix="/backup-retention-policies", tags=["backup-retention-policies"])


def _retention_service(sessions: Any) -> BackupRetentionService:
    return BackupRetentionService(session_factory=sessions)


@router.post(
    "",
    response_model=BackupRetentionPolicyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create retention policy",
    description="Create a backup retention policy for the current workspace.",
)
async def create_retention_policy(
    request: BackupRetentionPolicyCreate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> BackupRetentionPolicyResponse:
    """Create a backup retention policy."""
    repo = BackupRetentionPolicyRepository(sessions)
    policy = repo.create(
        workspace_id=workspace_id,
        **request.model_dump(),
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    return BackupRetentionPolicyResponse.model_validate(policy)


@router.get(
    "",
    response_model=list[BackupRetentionPolicyResponse],
    summary="List retention policies",
    description="List retention policies for the current workspace.",
)
async def list_retention_policies(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    is_active: bool | None = Query(None),
) -> list[BackupRetentionPolicyResponse]:
    """List retention policies for the workspace."""
    repo = BackupRetentionPolicyRepository(sessions)
    items = repo.list(workspace_id, skip=skip, limit=limit, is_active=is_active)
    return [BackupRetentionPolicyResponse.model_validate(i) for i in items]


@router.get(
    "/{policy_id}",
    response_model=BackupRetentionPolicyResponse,
    summary="Get retention policy",
    description="Get a single retention policy by ID (workspace-scoped).",
)
async def get_retention_policy(
    policy_id: UUID,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> BackupRetentionPolicyResponse:
    """Get retention policy by ID."""
    repo = BackupRetentionPolicyRepository(sessions)
    policy = repo.get(policy_id, workspace_id=workspace_id)
    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Retention policy {policy_id} not found",
        )
    return BackupRetentionPolicyResponse.model_validate(policy)


@router.put(
    "/{policy_id}",
    response_model=BackupRetentionPolicyResponse,
    summary="Update retention policy",
    description="Update a retention policy by ID (workspace-scoped).",
)
async def update_retention_policy(
    policy_id: UUID,
    request: BackupRetentionPolicyUpdate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> BackupRetentionPolicyResponse:
    """Update a retention policy."""
    repo = BackupRetentionPolicyRepository(sessions)
    updates = {k: v for k, v in request.model_dump(exclude_unset=True).items()}
    updates["updated_at"] = datetime.utcnow()
    policy = repo.update(policy_id, workspace_id=workspace_id, **updates)
    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Retention policy {policy_id} not found",
        )
    return BackupRetentionPolicyResponse.model_validate(policy)


@router.delete(
    "/{policy_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete retention policy",
    description="Delete a retention policy by ID (workspace-scoped).",
)
async def delete_retention_policy(
    policy_id: UUID,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> None:
    """Delete a retention policy."""
    repo = BackupRetentionPolicyRepository(sessions)
    deleted = repo.delete(policy_id, workspace_id=workspace_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Retention policy {policy_id} not found",
        )


@router.post(
    "/{policy_id}/apply",
    status_code=status.HTTP_200_OK,
    summary="Apply retention policy",
    description="Apply retention policy to prune expired backups.",
)
async def apply_retention_policy(
    policy_id: UUID,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> dict[str, Any]:
    """Apply retention policy to prune expired backups."""
    svc = _retention_service(sessions)
    result = svc.apply_policy(
        workspace_id=workspace_id,
        policy_id=str(policy_id),
    )
    return result
