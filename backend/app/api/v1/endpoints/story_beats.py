"""AI-STORY-STUDIO-FOUNDATION-v1: Story Beats API Endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_principal, get_current_workspace_id
from app.db.session import get_db
from app.repositories.story_repository import StoryRepository
from app.schemas.common import (
    MessageResponse,
    PaginatedResponse,
    PaginationParams,
)
from app.schemas.story import (
    StoryBeatCandidateLink,
    StoryBeatCreate,
    StoryBeatResponse,
    StoryBeatReorder,
    StoryBeatUpdate,
)
from app.services.auth import AuthPrincipal

router = APIRouter(prefix="/{story_id}/beats", tags=["story-beats"])


def get_story_repository(db: AsyncSession = Depends(get_db)) -> StoryRepository:
    """Get story repository instance."""
    return StoryRepository(db)


@router.get(
    "",
    response_model=PaginatedResponse[StoryBeatResponse],
    summary="List story beats",
    description="List all beats for a story ordered by position",
)
async def list_beats(
    story_id: UUID,
    pagination: PaginationParams = Depends(),
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    workspace_id: str = Depends(get_current_workspace_id),
) -> PaginatedResponse[StoryBeatResponse]:
    """List beats for a story with pagination."""
    # Verify story exists
    story = await repo.get_story_by_id(story_id)
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    beats = await repo.get_beats_by_story(str(story_id))
    total = len(beats)
    # Apply pagination manually since we get all beats
    start = (pagination.page - 1) * pagination.page_size
    end = start + pagination.page_size
    paginated_beats = beats[start:end]
    return PaginatedResponse.create(
        items=[StoryBeatResponse.model_validate(beat) for beat in paginated_beats],
        total=total,
        params=pagination,
    )


@router.post(
    "",
    response_model=StoryBeatResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new story beat",
    description="Create a new beat for a story",
)
async def create_beat(
    story_id: UUID,
    beat_data: StoryBeatCreate,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    workspace_id: str = Depends(get_current_workspace_id),
) -> StoryBeatResponse:
    """Create a new story beat."""
    # Verify story exists
    story = await repo.get_story_by_id(story_id)
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    # Verify story_id matches
    if beat_data.story_id != story_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Story ID in body does not match path parameter",
        )
    try:
        beat = await repo.create_beat(
            story_id=str(story_id),
            position=beat_data.position,
            beat_type=beat_data.beat_type,
            title=beat_data.title,
            description=beat_data.description,
            content=beat_data.content,
            characters=beat_data.characters,
            location=beat_data.location,
            time_of_day=beat_data.time_of_day,
            duration_estimate_minutes=beat_data.duration_estimate_minutes,
            candidate_id=str(beat_data.candidate_id) if beat_data.candidate_id else None,
            metadata=beat_data.metadata,
        )
    except IntegrityError as e:
        await repo.session.rollback()
        if "unique" in str(e).lower() or "duplicate" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Beat with this position already exists",
            )
        raise
    return StoryBeatResponse.model_validate(beat)


@router.get(
    "/{beat_id}",
    response_model=StoryBeatResponse,
    summary="Get beat by ID",
    description="Get a specific beat by its ID",
)
async def get_beat(
    story_id: UUID,
    beat_id: UUID,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    workspace_id: str = Depends(get_current_workspace_id),
) -> StoryBeatResponse:
    """Get beat by ID."""
    beat = await repo.get_beat_by_id(str(beat_id))
    if not beat or str(beat.story_id) != str(story_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Beat {beat_id} not found",
        )
    return StoryBeatResponse.model_validate(beat)


@router.patch(
    "/{beat_id}",
    response_model=StoryBeatResponse,
    summary="Update beat",
    description="Update an existing beat",
)
async def update_beat(
    story_id: UUID,
    beat_id: UUID,
    beat_data: StoryBeatUpdate,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    workspace_id: str = Depends(get_current_workspace_id),
) -> StoryBeatResponse:
    """Update beat by ID."""
    # Verify beat exists and belongs to story
    beat = await repo.get_beat_by_id(str(beat_id))
    if not beat or str(beat.story_id) != str(story_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Beat {beat_id} not found",
        )
    # Build update data, excluding None values to avoid overwriting with NULL
    update_data = {}
    if beat_data.position is not None:
        update_data["position"] = beat_data.position
    if beat_data.beat_type is not None:
        update_data["beat_type"] = beat_data.beat_type
    if beat_data.title is not None:
        update_data["title"] = beat_data.title
    if beat_data.description is not None:
        update_data["description"] = beat_data.description
    if beat_data.content is not None:
        update_data["content"] = beat_data.content
    if beat_data.characters is not None:
        update_data["characters"] = beat_data.characters
    if beat_data.location is not None:
        update_data["location"] = beat_data.location
    if beat_data.time_of_day is not None:
        update_data["time_of_day"] = beat_data.time_of_day
    if beat_data.duration_estimate_minutes is not None:
        update_data["duration_estimate_minutes"] = beat_data.duration_estimate_minutes
    if beat_data.candidate_id is not None:
        update_data["candidate_id"] = str(beat_data.candidate_id)
    if beat_data.metadata is not None:
        update_data["metadata"] = beat_data.metadata
    
    updated_beat = await repo.update_beat(
        beat_id=str(beat_id),
        **update_data,
    )
    return StoryBeatResponse.model_validate(updated_beat)


@router.delete(
    "/{beat_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete beat",
    description="Delete a beat by ID",
)
async def delete_beat(
    story_id: UUID,
    beat_id: UUID,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    workspace_id: str = Depends(get_current_workspace_id),
) -> None:
    """Delete beat by ID."""
    # Verify beat exists and belongs to story
    beat = await repo.get_beat_by_id(str(beat_id))
    if not beat or str(beat.story_id) != str(story_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Beat {beat_id} not found",
        )
    await repo.delete_beat(str(beat_id))
    return None


@router.post(
    "/reorder",
    response_model=MessageResponse,
    summary="Reorder beats",
    description="Reorder beats for a story (drag-drop support)",
)
async def reorder_beats(
    story_id: UUID,
    beat_positions: list[StoryBeatReorder],
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    workspace_id: str = Depends(get_current_workspace_id),
) -> MessageResponse:
    """Reorder beats for a story."""
    # Verify story exists
    story = await repo.get_story_by_id(story_id)
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    # Convert to dict[UUID, int] for reorder
    positions = {item.beat_id: item.position for item in beat_positions}
    await repo.reorder_beats(str(story_id), positions)
    return MessageResponse(message="Beats reordered successfully")


@router.post(
    "/{beat_id}/candidate",
    response_model=StoryBeatResponse,
    summary="Link candidate to beat",
    description="Link a media candidate to a beat",
)
async def link_candidate_to_beat(
    story_id: UUID,
    beat_id: UUID,
    link_data: StoryBeatCandidateLink,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    workspace_id: str = Depends(get_current_workspace_id),
) -> StoryBeatResponse:
    """Link a candidate to a beat."""
    # Verify beat exists and belongs to story
    beat = await repo.get_beat_by_id(str(beat_id))
    if not beat or str(beat.story_id) != str(story_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Beat {beat_id} not found",
        )
    # Verify candidate exists and belongs to same workspace as story
    candidate = await repo.get_media_asset_by_id(str(link_data.candidate_id))
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate {link_data.candidate_id} not found",
        )
    story = await repo.get_story_by_id(story_id)
    if candidate.workspace_id != story.workspace_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Candidate belongs to a different workspace",
        )
    updated_beat = await repo.link_candidate_to_beat(str(beat_id), str(link_data.candidate_id))
    return StoryBeatResponse.model_validate(updated_beat)


@router.delete(
    "/{beat_id}/candidate",
    response_model=StoryBeatResponse,
    summary="Unlink candidate from beat",
    description="Unlink a media candidate from a beat",
)
async def unlink_candidate_from_beat(
    story_id: UUID,
    beat_id: UUID,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    workspace_id: str = Depends(get_current_workspace_id),
) -> StoryBeatResponse:
    """Unlink a candidate from a beat."""
    # Verify beat exists and belongs to story
    beat = await repo.get_beat_by_id(str(beat_id))
    if not beat or str(beat.story_id) != str(story_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Beat {beat_id} not found",
        )
    # Check if there's a candidate to unlink
    if beat.candidate_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No candidate linked to this beat",
        )
    updated_beat = await repo.unlink_candidate_from_beat(str(beat_id))
    return StoryBeatResponse.model_validate(updated_beat)