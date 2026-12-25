"""CLIP-STUDIO-008: Render API endpoints."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_principal, get_current_workspace_id
from app.db.session import get_db
from app.db.models import Draft, Render
from app.db.render_repository import RenderRepository
from app.schemas.render import (
    RenderCreate,
    RenderListResponse,
    RenderRead,
    RenderVariantDetail,
    RenderValidationDetail,
)
from app.services.auth import AuthPrincipal
from app.workers import render_draft_task

router = APIRouter(prefix="/drafts", tags=["renders"])


def _check_workspace_membership(principal: AuthPrincipal, workspace_id: UUID) -> None:
    """Verify the authenticated user is a member of the workspace."""
    if str(principal.workspace_id) != str(workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: not a member of this workspace",
        )


@router.post(
    "/{draft_id}/render",
    response_model=RenderRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Render a draft to export variants",
    description="Queue a render job for a draft across export variants (9:16, 1:1, 16:9).",
)
async def create_render(
    draft_id: UUID,
    render_data: RenderCreate,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> RenderRead:
    """Queue a render job for the given draft."""
    # Verify workspace membership
    _check_workspace_membership(principal, UUID(current_workspace_id))

    from app.db.models import Draft

    result = await db.execute(select(Draft).where(Draft.id == str(draft_id)))
    draft = result.scalar_one_or_none()
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    _check_workspace_membership(principal, draft.workspace_id)
    if render_data.variant not in {"9:16", "1:1", "16:9"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown variant: {render_data.variant}",
        )

    # Queue the render task (Celery)
    task = render_draft_task.delay(
        draft_id=str(draft_id),
        version=draft.version,
        variants=[render_data.variant],
        output_dir=render_data.output_dir,
    )

    # Create a pending render record immediately so the client can poll
    from app.db.models import Render

    repo = RenderRepository(db)
    render = await repo.create_render(
        draft_id=draft.id,
        version=draft.version,
        status="queued",
        variant=render_data.variant,
        qa_details={"celery_task_id": task.id},
    )
    await db.commit()

    return RenderRead.model_validate(render)


@router.get(
    "/renders/{render_id}",
    response_model=RenderRead,
    summary="Get render by ID",
    description="Get a render record with its variants and validation details.",
)
async def get_render(
    render_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> RenderRead:
    """Get a render record by ID."""
    repo = RenderRepository(db)
    render = await repo.get_render_by_id(render_id)
    if not render:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Render {render_id} not found",
        )
    # Look up draft's workspace for membership check
    draft_result = await db.execute(select(Draft).where(Draft.id == render.draft_id))
    draft = draft_result.scalar_one_or_none()
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft for render {render_id} not found",
        )
    _check_workspace_membership(principal, draft.workspace_id)

    # Load variants
    variants = await repo.get_variants_for_render(render_id)
    response = RenderRead.model_validate(render)
    response.variants = variants
    return response


@router.get(
    "/renders/{render_id}/variants",
    response_model=list[RenderVariantDetail],
    summary="Get render variants",
    description="Get all variant details for a render including validation status.",
)
async def get_render_variants(
    render_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> list[RenderVariantDetail]:
    """Get variant details for a render."""
    repo = RenderRepository(db)
    render = await repo.get_render_by_id(render_id)
    if not render:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Render {render_id} not found",
        )
    # Look up draft's workspace for membership check
    draft_result = await db.execute(select(Draft).where(Draft.id == render.draft_id))
    draft = draft_result.scalar_one_or_none()
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft for render {render_id} not found",
        )
    _check_workspace_membership(principal, draft.workspace_id)

    variants = await repo.get_variants_for_render(render_id)
    details: list[RenderVariantDetail] = []
    for v in variants:
        checks = []
        qa = v.qa_details or {}
        for chk in qa.get("checks", []):
            checks.append(
                RenderValidationDetail(
                    name=chk.get("name", ""),
                    passed=chk.get("passed", False),
                    expected=chk.get("expected", ""),
                    actual=chk.get("actual", ""),
                    message=chk.get("message", ""),
                )
            )
        details.append(
            RenderVariantDetail(
                variant=v.variant,
                width=v.width,
                height=v.height,
                aspect_ratio=v.aspect_ratio,
                validation_passed=v.validation_passed,
                qa_details=qa,
                validation_checks=checks,
                file_path=v.file_path,
                file_size_bytes=v.file_size_bytes,
                duration_ms=v.duration_ms,
            )
        )
    return details


@router.get(
    "/{draft_id}/renders",
    response_model=RenderListResponse,
    summary="List renders for a draft",
    description="List all renders for a draft with pagination.",
)
async def list_renders_for_draft(
    draft_id: UUID,
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> RenderListResponse:
    """List renders for a draft."""
    from app.db.models import Draft

    result = await db.execute(select(Draft).where(Draft.id == str(draft_id)))
    draft = result.scalar_one_or_none()
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    _check_workspace_membership(principal, draft.workspace_id)

    repo = RenderRepository(db)
    renders = await repo.get_renders_for_draft(draft_id, skip=skip, limit=limit)
    total = await repo.count_renders_for_draft(draft_id)

    response_renders = []
    for render in renders:
        variants = await repo.get_variants_for_render(render.id)
        r = RenderRead.model_validate(render)
        r.variants = variants
        response_renders.append(r)

    return RenderListResponse(renders=response_renders, total=total)
