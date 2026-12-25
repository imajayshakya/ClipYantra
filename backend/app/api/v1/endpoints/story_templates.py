"""AI-STORY-STUDIO-FOUNDATION-v1: Story Templates API Endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_principal, get_current_workspace_id
from app.db.models import StoryTemplate
from app.db.session import get_db
from app.repositories.story_repository import StoryRepository
from app.schemas.common import MessageResponse, PaginatedResponse, PaginationParams
from app.schemas.story import (
    StoryTemplateCreate,
    StoryTemplateResponse,
    StoryTemplateUpdate,
)
from app.services.auth import AuthPrincipal

router = APIRouter(prefix="/story-templates", tags=["story-templates"])


def _check_workspace_membership(principal: AuthPrincipal, workspace_id: UUID) -> None:
    """Verify the authenticated user is a member of the workspace."""
    if str(principal.workspace_id) != str(workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: not a member of this workspace",
        )


@router.post(
    "",
    response_model=StoryTemplateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new story template",
    description="Create a new workspace story template",
)
async def create_template(
    template_data: StoryTemplateCreate,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryTemplateResponse:
    """Create a new story template."""
    # Verify workspace membership
    _check_workspace_membership(principal, UUID(current_workspace_id))
    
    # Can only create templates in own workspace
    workspace_id = template_data.workspace_id or UUID(current_workspace_id)
    _check_workspace_membership(principal, workspace_id)
    
    repo = StoryRepository(db)
    template_dict = template_data.model_dump()
    template_dict["workspace_id"] = workspace_id
    template_dict["is_system"] = False  # Only system can create system templates
    
    template = await repo.create_template(**template_dict)
    await db.commit()
    
    return StoryTemplateResponse.model_validate(template)


@router.get(
    "",
    response_model=PaginatedResponse[StoryTemplateResponse],
    summary="List story templates",
    description="List all story templates with pagination and filtering (system + workspace + public)",
)
async def list_templates(
    workspace_id: UUID | None = None,
    category: str | None = None,
    is_public: bool | None = None,
    is_system: bool | None = None,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> PaginatedResponse[StoryTemplateResponse]:
    """List templates with pagination - includes system templates, public templates, and workspace templates."""
    # Default to current workspace if not specified
    effective_workspace_id = workspace_id or UUID(current_workspace_id)
    
    # Verify workspace membership
    _check_workspace_membership(principal, effective_workspace_id)
    
    repo = StoryRepository(db)
    
    # Build query to include:
    # - System templates (is_system=True, workspace_id=None)
    # - Public templates (is_public=True)
    # - Workspace templates (workspace_id=effective_workspace_id)
    from sqlalchemy import or_
    
    query = select(StoryTemplate).where(
        or_(
            StoryTemplate.is_system == True,
            StoryTemplate.is_public == True,
            StoryTemplate.workspace_id == effective_workspace_id,
        )
    )
    
    if category is not None:
        query = query.where(StoryTemplate.category == category)
    if is_public is not None:
        query = query.where(StoryTemplate.is_public == is_public)
    if is_system is not None:
        query = query.where(StoryTemplate.is_system == is_system)
    
    query = query.order_by(StoryTemplate.is_system.desc(), StoryTemplate.created_at.desc())
    query = query.offset(pagination.offset).limit(pagination.limit)
    
    result = await db.execute(query)
    templates = list(result.scalars().all())
    
    # Count with same filters
    count_query = select(func.count(StoryTemplate.id)).where(
        or_(
            StoryTemplate.is_system == True,
            StoryTemplate.is_public == True,
            StoryTemplate.workspace_id == effective_workspace_id,
        )
    )
    
    if category is not None:
        count_query = count_query.where(StoryTemplate.category == category)
    if is_public is not None:
        count_query = count_query.where(StoryTemplate.is_public == is_public)
    if is_system is not None:
        count_query = count_query.where(StoryTemplate.is_system == is_system)
    
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    
    return PaginatedResponse.create(
        items=[StoryTemplateResponse.model_validate(t) for t in templates],
        total=total,
        params=pagination,
    )


@router.get(
    "/{template_id}",
    response_model=StoryTemplateResponse,
    summary="Get template by ID",
    description="Get a specific template by its ID",
)
async def get_template(
    template_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryTemplateResponse:
    """Get template by ID with access control."""
    repo = StoryRepository(db)
    template = await repo.get_template_by_id(template_id)
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Template {template_id} not found",
        )
    
    # Access control: system templates, public templates, or workspace templates
    if not template.is_system and not template.is_public:
        if template.workspace_id and str(template.workspace_id) != current_workspace_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Template not accessible in this workspace",
            )
    
    return StoryTemplateResponse.model_validate(template)


@router.patch(
    "/{template_id}",
    response_model=StoryTemplateResponse,
    summary="Update template",
    description="Update an existing workspace template (not system templates)",
)
async def update_template(
    template_id: UUID,
    template_data: StoryTemplateUpdate,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryTemplateResponse:
    """Update template by ID with ownership check."""
    repo = StoryRepository(db)
    template = await repo.get_template_by_id(template_id)
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Template {template_id} not found",
        )
    
    # Cannot modify system templates
    if template.is_system:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot modify system templates",
        )
    
    # Verify workspace membership and ownership
    _check_workspace_membership(principal, template.workspace_id or UUID(current_workspace_id))
    
    # Update template
    update_data = template_data.model_dump(exclude_unset=True)
    # Prevent changing is_system
    update_data.pop("is_system", None)
    
    updated_template = await repo.update_template(template_id, **update_data)
    await db.commit()
    
    return StoryTemplateResponse.model_validate(updated_template)


@router.delete(
    "/{template_id}",
    response_model=MessageResponse,
    summary="Delete template",
    description="Delete a workspace template by ID (not system templates)",
)
async def delete_template(
    template_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> MessageResponse:
    """Delete template by ID with ownership check."""
    repo = StoryRepository(db)
    template = await repo.get_template_by_id(template_id)
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Template {template_id} not found",
        )
    
    # Cannot delete system templates
    if template.is_system:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete system templates",
        )
    
    # Verify workspace membership and ownership
    _check_workspace_membership(principal, template.workspace_id or UUID(current_workspace_id))
    
    # Delete template
    await repo.delete_template(template_id)
    await db.commit()
    
    return MessageResponse(message="Template deleted successfully")