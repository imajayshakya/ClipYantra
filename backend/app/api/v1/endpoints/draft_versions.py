"""CLIP-STUDIO-001: Draft Versions API Endpoints."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_principal, get_current_workspace_id
from app.db.session import get_db
from app.repositories.draft_repository import DraftRepository
from app.schemas.common import MessageResponse, PaginatedResponse, PaginationParams
from app.schemas.draft import (
    DraftVersionResponse,
    DraftVersionListParams,
    RestoreVersionRequest,
    RestoreVersionResponse,
)
from app.services.auth import AuthPrincipal

router = APIRouter(prefix="/drafts", tags=["draft-versions"])


def _check_workspace_membership(principal: AuthPrincipal, workspace_id: UUID) -> None:
    """Verify the authenticated user is a member of the workspace."""
    if str(principal.workspace_id) != str(workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: not a member of this workspace",
        )


@router.get(
    "/{draft_id}/versions",
    response_model=PaginatedResponse[DraftVersionResponse],
    summary="List draft versions",
    description="List all versions of a draft with pagination",
)
async def list_draft_versions(
    draft_id: UUID,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> PaginatedResponse[DraftVersionResponse]:
    """List draft versions with pagination."""
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id)
    
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    versions = await repo.get_draft_versions(
        draft_id=draft_id,
        skip=pagination.offset,
        limit=pagination.limit,
    )
    
    total = await repo.count_draft_versions(draft_id)
    
    return PaginatedResponse.create(
        items=[DraftVersionResponse.model_validate(v) for v in versions],
        total=total,
        params=pagination,
    )


@router.get(
    "/{draft_id}/versions/latest",
    response_model=DraftVersionResponse,
    summary="Get latest draft version",
    description="Get the latest version of a draft",
)
async def get_latest_draft_version(
    draft_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> DraftVersionResponse:
    """Get latest draft version."""
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id)
    
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    version = await repo.get_latest_version(draft_id)
    
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No versions found for draft {draft_id}",
        )
    
    return DraftVersionResponse.model_validate(version)


@router.post(
    "/{draft_id}/versions",
    response_model=DraftVersionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create draft version",
    description="Create a new version snapshot of the draft",
)
async def create_draft_version(
    draft_id: UUID,
    change_summary: str | None = None,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> DraftVersionResponse:
    """Create a new version snapshot of the draft."""
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id, with_tracks=True)
    
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    # Create version from current draft state (next version number)
    next_version = draft.version + 1
    
    # Increment draft version first so it's included in the flush
    draft.version = next_version
    
    version = await repo.create_version(
        draft_id=str(draft_id),
        version=next_version,
        title=draft.title,
        description=draft.description,
        timeline=draft.timeline,
        source_map=draft.source_map,
        metadata=draft.metadata,
        created_by=str(principal.user_id),
        change_summary=change_summary,
    )
    
    await db.commit()
    
    return DraftVersionResponse.model_validate(version)


@router.post(
    "/{draft_id}/restore/{version_number}",
    response_model=RestoreVersionResponse,
    summary="Restore draft to version",
    description="Restore draft to a previous version (creates new version)",
)
async def restore_draft_version(
    draft_id: UUID,
    version_number: int,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> RestoreVersionResponse:
    """Restore draft to a previous version."""
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id)
    
    if not draft:
        return RestoreVersionResponse(
            success=False,
            error=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    # Get the version to restore
    version = await repo.get_version_by_number(draft_id, version_number)
    
    if not version:
        return RestoreVersionResponse(
            success=False,
            error=f"Version {version_number} not found for draft {draft_id}",
        )
    
    # Restore draft to version state
    restored_draft = await repo.restore_version(
        draft_id=draft_id,
        expected_version=draft.version,
        version=version,
        created_by=str(principal.user_id),
    )
    
    if not restored_draft:
        return RestoreVersionResponse(
            success=False,
            error="Draft was modified by another user. Please refresh and try again.",
        )
    
    await db.commit()
    
    return RestoreVersionResponse(
        success=True,
        draft=DraftResponse.model_validate(restored_draft),
    )


# Import needed for RestoreVersionResponse
from app.schemas.draft import DraftResponse