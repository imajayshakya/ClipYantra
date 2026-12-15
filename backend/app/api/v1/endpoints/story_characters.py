"""AI-STORY-STUDIO-FOUNDATION-v1: Story Characters API Endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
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
    AddCharacterToStoryRequest,
    StoryCharacterCreate,
    StoryCharacterResponse,
    StoryCharacterUpdate,
)
from app.services.auth import AuthPrincipal

# Router for workspace-scoped character library
workspace_router = APIRouter(prefix="/workspaces/{workspace_id}/characters", tags=["workspace-characters"])


# Router for story-scoped characters
story_router = APIRouter(prefix="/stories/{story_id}/characters", tags=["story-characters"])


# Router for character operations by ID
character_router = APIRouter(prefix="/characters", tags=["characters"])


def get_story_repository(db: AsyncSession = Depends(get_db)) -> StoryRepository:
    """Get story repository instance."""
    return StoryRepository(db)


# =========================================================================
# Workspace Character Library Endpoints
# =========================================================================


@workspace_router.get(
    "",
    response_model=PaginatedResponse[StoryCharacterResponse],
    summary="List workspace characters (library)",
    description="List all characters in the workspace library (story_id is null)",
)
async def list_workspace_characters(
    workspace_id: UUID,
    pagination: PaginationParams = Depends(),
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> PaginatedResponse[StoryCharacterResponse]:
    """List characters in the workspace library with pagination."""
    characters = await repo.get_characters_by_workspace(str(workspace_id))
    total = len(characters)
    start = (pagination.page - 1) * pagination.page_size
    end = start + pagination.page_size
    paginated_characters = characters[start:end]
    return PaginatedResponse.create(
        items=[StoryCharacterResponse.model_validate(c) for c in paginated_characters],
        total=total,
        params=pagination,
    )


@workspace_router.post(
    "",
    response_model=StoryCharacterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create library character",
    description="Create a new character in the workspace library",
)
async def create_library_character(
    workspace_id: UUID,
    character_data: StoryCharacterCreate,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryCharacterResponse:
    """Create a new character in the workspace library."""
    # Verify workspace_id matches
    if character_data.workspace_id != workspace_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workspace ID in body does not match path parameter",
        )
    character = await repo.create_character(
        workspace_id=str(workspace_id),
        story_id=None,  # Library characters have no story
        name=character_data.name,
        role=character_data.role,
        description=character_data.description,
        traits=character_data.traits,
        voice_reference_key=character_data.voice_reference_key,
        visual_reference_key=character_data.visual_reference_key,
        metadata=character_data.metadata,
    )
    return StoryCharacterResponse.model_validate(character)


# =========================================================================
# Story-Scoped Character Endpoints
# =========================================================================


@story_router.get(
    "",
    response_model=PaginatedResponse[StoryCharacterResponse],
    summary="List story characters",
    description="List all characters associated with a story",
)
async def list_story_characters(
    story_id: UUID,
    pagination: PaginationParams = Depends(),
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> PaginatedResponse[StoryCharacterResponse]:
    """List characters for a story with pagination."""
    # Verify story exists
    story = await repo.get_story_by_id(str(story_id))
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )
    characters = await repo.get_characters_by_story(str(story_id))
    total = len(characters)
    start = (pagination.page - 1) * pagination.page_size
    end = start + pagination.page_size
    paginated_characters = characters[start:end]
    return PaginatedResponse.create(
        items=[StoryCharacterResponse.model_validate(c) for c in paginated_characters],
        total=total,
        params=pagination,
    )


@story_router.post(
    "",
    response_model=StoryCharacterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add character to story",
    description="Add a character to a story (from library or create new)",
)
async def add_character_to_story(
    story_id: UUID,
    request: AddCharacterToStoryRequest,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryCharacterResponse:
    """Add a character to a story."""
    # Verify story exists
    story = await repo.get_story_by_id(str(story_id))
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story {story_id} not found",
        )

    if request.character_id:
        # Adding existing library character to story
        character = await repo.add_character_to_story(str(story_id), str(request.character_id))
        if not character:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Character {request.character_id} not found or workspace mismatch",
            )
        # Apply trait overrides if provided
        if request.traits:
            # Merge library traits with provided traits (provided takes precedence)
            library_traits = character.traits or {}
            merged_traits = {**library_traits, **request.traits}
            character = await repo.update_character(
                character_id=str(character.id),
                traits=merged_traits,
            )
    else:
        # Creating new story-specific character
        character = await repo.create_character(
            workspace_id=str(story.workspace_id),
            story_id=str(story_id),
            name=request.name,
            role=request.role,
            description=request.description,
            traits=request.traits,
            voice_reference_key=request.voice_reference_key,
            visual_reference_key=request.visual_reference_key,
            metadata=request.metadata,
        )
    return StoryCharacterResponse.model_validate(character)


@story_router.delete(
    "/{character_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove character from story",
    description="Remove a character from a story",
)
async def remove_character_from_story(
    story_id: UUID,
    character_id: UUID,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> None:
    """Remove a character from a story."""
    # Verify character exists and belongs to this story
    character = await repo.get_character_by_id(str(character_id))
    if not character or str(character.story_id) != str(story_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Character {character_id} not found in story {story_id}",
        )
    await repo.delete_character(str(character_id))
    return None


# =========================================================================
# Character Operations by ID (Get, Update, Delete)
# =========================================================================


@character_router.get(
    "/{character_id}",
    response_model=StoryCharacterResponse,
    summary="Get character by ID",
    description="Get a character by ID (library or story-scoped)",
)
async def get_character(
    character_id: UUID,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryCharacterResponse:
    """Get character by ID."""
    character = await repo.get_character_by_id(str(character_id))
    if not character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Character {character_id} not found",
        )
    return StoryCharacterResponse.model_validate(character)


@character_router.patch(
    "/{character_id}",
    response_model=StoryCharacterResponse,
    summary="Update character",
    description="Update an existing character (library or story-scoped)",
)
async def update_character(
    character_id: UUID,
    character_data: StoryCharacterUpdate,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> StoryCharacterResponse:
    """Update character by ID."""
    # Verify character exists
    character = await repo.get_character_by_id(str(character_id))
    if not character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Character {character_id} not found",
        )
    
    # Build update data, excluding None values to avoid overwriting with NULL
    update_data = {}
    if character_data.name is not None:
        update_data["name"] = character_data.name
    if character_data.role is not None:
        update_data["role"] = character_data.role
    if character_data.description is not None:
        update_data["description"] = character_data.description
    if character_data.traits is not None:
        update_data["traits"] = character_data.traits
    if character_data.voice_reference_key is not None:
        update_data["voice_reference_key"] = character_data.voice_reference_key
    if character_data.visual_reference_key is not None:
        update_data["visual_reference_key"] = character_data.visual_reference_key
    if character_data.metadata is not None:
        update_data["metadata"] = character_data.metadata
    
    character = await repo.update_character(
        character_id=str(character_id),
        **update_data,
    )
    return StoryCharacterResponse.model_validate(character)


@character_router.delete(
    "/{character_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete character",
    description="Delete a character from library or story",
)
async def delete_character(
    character_id: UUID,
    repo: StoryRepository = Depends(get_story_repository),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> None:
    """Delete character by ID."""
    character = await repo.get_character_by_id(str(character_id))
    if not character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Character {character_id} not found",
        )
    await repo.delete_character(str(character_id))
    return None