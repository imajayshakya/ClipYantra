"""AI-STORY-STUDIO-FOUNDATION-v1: Stories API Endpoints."""

import json
import uuid
from typing import AsyncGenerator
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_principal, get_current_workspace_id
from app.db.models import (
    MediaAsset,
    ProcessingJob,
    SourceRecord,
    SourceRights,
    Story,
    StoryGeneration,
    StoryTemplate,
)
from app.db.scene_rights import RightsDeclaration
from app.db.session import get_db
from app.repositories.story_repository import StoryRepository
from app.schemas.common import MessageResponse, PaginatedResponse, PaginationParams
from app.schemas.story import (
    StoryCreate,
    StoryResponse,
    StoryUpdate,
    StoryDetailResponse,
    StoryWithRelationsResponse,
    StoryGenerationRequest,
    StoryGenerationResponse,
    StoryGenerationStatusResponse,
    StoryExportRequest,
    StoryExportResponse,
    StoryRegenerateRequest,
    ClipStudioExportRequest,
    ClipStudioExportResponse,
)
from app.services.story_export import StoryExport
from app.services.auth import AuthPrincipal
from app.workers.story_generation_job import story_generation_task

router = APIRouter(prefix="/stories", tags=["stories"])


def _check_workspace_membership(principal: AuthPrincipal, workspace_id: UUID) -> None:
    """Verify the authenticated user is a member of the workspace."""
    if str(principal.workspace_id) != str(workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: not a member of this workspace",
        )


def _check_story_ownership(story: Story, user_id: UUID) -> None:
    """Verify the user owns the story."""
    if str(story.owner_user_id) != str(user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: not the owner of this story",
        )


@router.post(
    "",
    response_model=StoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new story",
    description="Create a new story in the workspace from a media asset and template",
)
async def create_story(
    story_data: StoryCreate,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    workspace_id: str = Depends(get_current_workspace_id),
) -> StoryResponse:
    """Create a new story with rights enforcement."""
    # Verify workspace membership
    _check_workspace_membership(principal, UUID(workspace_id))

    # Verify template exists and is accessible
    if story_data.template_id:
        template = await db.get(StoryTemplate, story_data.template_id)
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Template {story_data.template_id} not found",
            )
        # Check template access: system templates, public templates, or workspace templates
        if not template.is_system and not template.is_public:
            if template.workspace_id and str(template.workspace_id) != workspace_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Template not accessible in this workspace",
                )

    # Create story
    repo = StoryRepository(db)
    story_dict = story_data.model_dump()
    story_dict["workspace_id"] = UUID(workspace_id)
    story_dict["owner_user_id"] = principal.user_id
    
    story = await repo.create_story(**story_dict)
    await db.commit()
    
    return StoryResponse.model_validate(story)


@router.get(
    "",
    response_model=PaginatedResponse[StoryResponse],
    summary="List stories",
    description="List all stories with pagination and filtering by status/profile",
)
async def list_stories(
    workspace_id: UUID | None = None,
    owner_user_id: UUID | None = None,
    template_id: UUID | None = None,
    story_status: str | None = None,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> PaginatedResponse[StoryResponse]:
    """List stories with pagination and filtering."""
    # Default to current workspace if not specified
    effective_workspace_id = workspace_id or UUID(current_workspace_id)
    
    # Verify workspace membership
    _check_workspace_membership(principal, effective_workspace_id)
    
    # Only allow listing own stories unless admin (future enhancement)
    effective_owner_id = owner_user_id or principal.user_id
    if effective_owner_id != principal.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot list stories of other users",
        )

    repo = StoryRepository(db)
    stories = await repo.list_stories(
        workspace_id=effective_workspace_id,
        owner_user_id=effective_owner_id,
        template_id=template_id,
        status=story_status,
        skip=pagination.offset,
        limit=pagination.limit,
        order_by="created_at",
    )
    
    total = await repo.count_stories(
        workspace_id=effective_workspace_id,
        owner_user_id=effective_owner_id,
        template_id=template_id,
        status=story_status,
    )
    
    return PaginatedResponse.create(
        items=[StoryResponse.model_validate(s) for s in stories],
        total=total,
        params=pagination,
    )


@router.get(
    "/{story_id}",
    response_model=StoryDetailResponse,
    summary="Get story by ID",
    description="Get a specific story by its ID with template relation",
)
async def get_story(
    story_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryDetailResponse:
    """Get story by ID with access control."""
    repo = StoryRepository(db)
    story = await repo.get_story_by_id(story_id)
    
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, story.workspace_id)
    
    # Load template if exists
    template = None
    if story.template_id:
        template_result = await db.execute(
            select(StoryTemplate).where(StoryTemplate.id == story.template_id)
        )
        template = template_result.scalar_one_or_none()
    
    # Count relations
    beats_count = len(story.beats) if story.beats else 0
    characters_count = len(story.characters) if story.characters else 0
    generations_count = len(story.generations) if story.generations else 0
    
    return StoryDetailResponse(
        **StoryResponse.model_validate(story).model_dump(),
        template=template,
        beats_count=beats_count,
        characters_count=characters_count,
        generations_count=generations_count,
    )


@router.get(
    "/{story_id}/detail",
    response_model=StoryWithRelationsResponse,
    summary="Get story with beats and characters",
    description="Get a specific story with all beats and characters",
)
async def get_story_detail(
    story_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryWithRelationsResponse:
    """Get story with beats and characters."""
    repo = StoryRepository(db)
    story = await repo.get_story_by_id(story_id)
    
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, story.workspace_id)
    
    # Load beats and characters
    beats = await repo.list_beats(story_id=story_id, order_by="position")
    characters = await repo.list_characters(story_id=story_id)
    
    return StoryWithRelationsResponse(
        **StoryResponse.model_validate(story).model_dump(),
        beats=beats,
        characters=characters,
    )


@router.patch(
    "/{story_id}",
    response_model=StoryResponse,
    summary="Update story",
    description="Update an existing story",
)
async def update_story(
    story_id: UUID,
    story_data: StoryUpdate,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryResponse:
    """Update story by ID with ownership check."""
    repo = StoryRepository(db)
    story = await repo.get_story_by_id(story_id)
    
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    
    # Verify workspace membership and ownership
    _check_workspace_membership(principal, story.workspace_id)
    _check_story_ownership(story, principal.user_id)
    
    # Update story
    update_data = story_data.model_dump(exclude_unset=True)
    updated_story = await repo.update_story(story_id, **update_data)
    await db.commit()
    
    return StoryResponse.model_validate(updated_story)


@router.delete(
    "/{story_id}",
    response_model=MessageResponse,
    summary="Delete story",
    description="Delete a story by ID (owner only)",
)
async def delete_story(
    story_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> MessageResponse:
    """Delete story by ID with ownership check."""
    repo = StoryRepository(db)
    story = await repo.get_story_by_id(story_id)
    
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    
    # Verify workspace membership and ownership
    _check_workspace_membership(principal, story.workspace_id)
    _check_story_ownership(story, principal.user_id)
    
    # Delete story (cascades to beats, characters, generations)
    await repo.delete_story(story_id)
    await db.commit()
    
    return MessageResponse(message="Story deleted successfully")


@router.post(
    "/{story_id}/generate",
    response_model=StoryGenerationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger story generation",
    description="Start AI story generation job. Returns job_id for SSE polling.",
)
async def generate_story(
    story_id: UUID,
    generation_request: StoryGenerationRequest,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryGenerationResponse:
    """Trigger story generation - returns 202 with job_id."""
    repo = StoryRepository(db)
    story = await repo.get_story_by_id(story_id)
    
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, story.workspace_id)
    
    # Check if story is in draft status (can only generate from draft)
    if story.status != "draft" and story.status != "generating":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot generate story in '{story.status}' status. Story must be in 'draft' or 'generating' status.",
        )
    
    # Update story status to generating
    await repo.update_story(story_id, status="generating")
    await db.commit()
    
    # Queue Celery task
    task = story_generation_task.delay(
        story_id=str(story_id),
        template_id=str(generation_request.template_id) if generation_request.template_id else None,
        candidate_media_asset_ids=generation_request.candidate_media_asset_ids,
        provider=generation_request.provider,
        model=generation_request.model,
        custom_instructions=generation_request.custom_instructions,
        additional_context=generation_request.additional_context,
        user_id=str(principal.user_id),
    )
    
    # Get the job ID from the ProcessingJob that was created
    # We need to query for it using the identity hash
    from app.workers.story_generation_job import compute_identity_hash
    from app.core.config import get_settings
    
    settings = get_settings()
    identity_hash = compute_identity_hash(
        story_id=str(story_id),
        template_id=str(generation_request.template_id) if generation_request.template_id else None,
        candidate_media_asset_ids=generation_request.candidate_media_asset_ids,
        provider=generation_request.provider,
        model=generation_request.model,
    )
    
    # Find the job
    job_result = await db.execute(
        select(ProcessingJob).where(
            ProcessingJob.job_kind == "story_generation",
            ProcessingJob.identity_hash == identity_hash,
        )
    )
    job = job_result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create generation job",
        )
    
    return StoryGenerationResponse(
        job_id=str(job.id),
        status="queued",
        message="Story generation job queued successfully",
        sse_url=f"/api/v1/stories/{story_id}/generation?job_id={job.id}",
    )


@router.get(
    "/{story_id}/generation",
    summary="Poll generation status via SSE",
    description="Server-Sent Events endpoint for real-time generation progress",
)
async def generation_status_sse(
    story_id: UUID,
    job_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StreamingResponse:
    """SSE endpoint for generation progress polling."""
    repo = StoryRepository(db)
    story = await repo.get_story_by_id(story_id)
    
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, story.workspace_id)
    
    # If job_id not provided, find the latest generation job for this story
    if job_id is None:
        job_result = await db.execute(
            select(ProcessingJob)
            .where(
                ProcessingJob.job_kind == "story_generation",
                ProcessingJob.workspace_id == story.workspace_id,
            )
            .order_by(ProcessingJob.created_at.desc())
            .limit(1)
        )
        job = job_result.scalar_one_or_none()
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No generation job found for this story",
            )
        job_id = job.id
    else:
        # Verify job exists and belongs to this story
        job_result = await db.execute(
            select(ProcessingJob).where(ProcessingJob.id == job_id)
        )
        job = job_result.scalar_one_or_none()
        if not job or str(job.workspace_id) != str(story.workspace_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Generation job {job_id} not found",
            )
    
    async def event_generator() -> AsyncGenerator[str, None]:
        """Generate SSE events for job progress."""
        last_progress = -1
        last_stage = None
        last_status = None
        
        while True:
            # Check if client disconnected
            # Note: In FastAPI, we can't easily check client disconnect in sync generator
            # This is a limitation - we'll rely on the loop breaking naturally
            
            # Fetch latest job status
            job_result = await db.execute(
                select(ProcessingJob).where(ProcessingJob.id == job_id)
            )
            current_job = job_result.scalar_one_or_none()
            
            if not current_job:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Job not found'})}\n\n"
                break
            
            # Check for status change
            if (current_job.progress_percent != last_progress or 
                current_job.current_stage != last_stage or 
                current_job.status != last_status):
                
                data = {
                    "type": "progress",
                    "job_id": str(job_id),
                    "status": current_job.status,
                    "stage": current_job.current_stage,
                    "progress": current_job.progress_percent,
                    "error": current_job.error,
                }
                
                yield f"data: {json.dumps(data)}\n\n"
                
                last_progress = current_job.progress_percent
                last_stage = current_job.current_stage
                last_status = current_job.status
                
                # If completed or failed, send final event and break
                if current_job.status in ("completed", "failed"):
                    # Get generation record if completed
                    if current_job.status == "completed":
                        gen_result = await db.execute(
                            select(StoryGeneration).where(StoryGeneration.job_id == job_id)
                        )
                        generation = gen_result.scalar_one_or_none()
                        if generation:
                            yield f"data: {json.dumps({'type': 'complete', 'generation_id': str(generation.id)})}\n\n"
                    break
            
            # Small delay to avoid busy polling
            import asyncio
            await asyncio.sleep(1)
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )


@router.post(
    "/{story_id}/regenerate",
    response_model=StoryGenerationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Regenerate story with modified parameters",
    description="Retry generation with different template, candidates, or provider settings",
)
async def regenerate_story(
    story_id: UUID,
    regenerate_request: StoryRegenerateRequest,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryGenerationResponse:
    """Regenerate story with modified parameters."""
    repo = StoryRepository(db)
    story = await repo.get_story_by_id(story_id)
    
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, story.workspace_id)
    
    # Check ownership
    _check_story_ownership(story, principal.user_id)
    
    # Update story status to generating
    await repo.update_story(story_id, status="generating")
    await db.commit()
    
    # Queue Celery task with new parameters
    task = story_generation_task.delay(
        story_id=str(story_id),
        template_id=str(regenerate_request.template_id) if regenerate_request.template_id else None,
        candidate_media_asset_ids=regenerate_request.candidate_media_asset_ids,
        provider=regenerate_request.provider,
        model=regenerate_request.model,
        custom_instructions=regenerate_request.custom_instructions,
        additional_context=regenerate_request.additional_context,
        user_id=str(principal.user_id),
    )
    
    # Find the created job
    from app.workers.story_generation_job import compute_identity_hash
    from app.core.config import get_settings
    
    settings = get_settings()
    identity_hash = compute_identity_hash(
        story_id=str(story_id),
        template_id=str(regenerate_request.template_id) if regenerate_request.template_id else None,
        candidate_media_asset_ids=regenerate_request.candidate_media_asset_ids,
        provider=regenerate_request.provider,
        model=regenerate_request.model,
    )
    
    job_result = await db.execute(
        select(ProcessingJob).where(
            ProcessingJob.job_kind == "story_generation",
            ProcessingJob.identity_hash == identity_hash,
        )
    )
    job = job_result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create regeneration job",
        )
    
    return StoryGenerationResponse(
        job_id=str(job.id),
        status="queued",
        message="Story regeneration job queued successfully",
        sse_url=f"/api/v1/stories/{story_id}/generation?job_id={job.id}",
    )


@router.post(
    "/{story_id}/export",
    response_model=ClipStudioExportResponse,
    summary="Export story as Clip Studio spec",
    description="Export story to Clip Studio JSON format with timeline, tracks, clips, and assets",
)
async def export_story(
    story_id: UUID,
    export_request: ClipStudioExportRequest,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> ClipStudioExportResponse:
    """Export story as Clip Studio specification."""
    repo = StoryRepository(db)
    story = await repo.get_story_by_id(story_id)
    
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, story.workspace_id)
    
    # Load beats, characters, and candidates
    beats = await repo.list_beats(story_id=story_id, order_by="position")
    characters = await repo.list_characters(story_id=story_id)
    
    # Get candidate media assets from story
    candidate_ids = []
    for beat in beats:
        if beat.candidate_id:
            candidate_ids.append(str(beat.candidate_id))
    
    # Fetch media assets for candidates
    media_assets = {}
    if candidate_ids:
        from uuid import UUID as UUIDType
        asset_result = await db.execute(
            select(MediaAsset).where(MediaAsset.id.in_([UUIDType(cid) for cid in candidate_ids]))
        )
        for asset in asset_result.scalars().all():
            media_assets[str(asset.id)] = asset
    
    # Fetch candidates (StoryBeat candidates are media assets)
    # We need to get the MediaAsset records for the candidate_ids
    candidates = []
    if candidate_ids:
        from uuid import UUID as UUIDType
        candidate_result = await db.execute(
            select(MediaAsset).where(MediaAsset.id.in_([UUIDType(cid) for cid in candidate_ids]))
        )
        candidates = list(candidate_result.scalars().all())
    
    # Export using StoryExport service
    export_service = StoryExport(db)
    spec, metadata = await export_service.export_story(
        story=story,
        beats=beats,
        characters=characters,
        candidates=candidates,
        media_assets=media_assets,
    )
    
    # Store exported spec in story
    await repo.update_story(
        story_id,
        exported_spec=spec.model_dump(),
        exported_at=metadata.generated_at,
    )
    await db.commit()
    
    return ClipStudioExportResponse(
        spec=spec.model_dump(),
        metadata=metadata.model_dump(),
        download_url=None,  # Could be implemented with file storage
    )


# Need to import StoryTemplateResponse, StoryBeatResponse, StoryCharacterResponse
from app.schemas.story import (
    StoryTemplateResponse,
    StoryBeatResponse,
    StoryCharacterResponse,
)