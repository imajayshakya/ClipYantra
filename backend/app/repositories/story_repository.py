"""AI-STORY-STUDIO-FOUNDATION-v1: Story Repository (Placeholder)."""

from abc import ABC
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import BaseModel
from app.db.models import (
    Story,
    StoryTemplate,
    StoryCharacter,
    StoryBeat,
    StoryGeneration,
    MediaAsset,
)


class StoryRepositoryBase(ABC):
    """Base interface for story repository."""

    async def create_story(self, **kwargs: Any) -> Story:
        """Create a new story."""
        raise NotImplementedError

    async def get_story_by_id(self, story_id: UUID) -> Story | None:
        """Get story by ID."""
        raise NotImplementedError

    async def update_story(self, story_id: UUID, **kwargs: Any) -> Story | None:
        """Update story by ID."""
        raise NotImplementedError

    async def delete_story(self, story_id: UUID) -> bool:
        """Delete story by ID."""
        raise NotImplementedError

    async def list_stories(
        self,
        *,
        workspace_id: UUID | None = None,
        owner_user_id: UUID | None = None,
        template_id: UUID | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[Story]:
        """List stories with filtering and pagination."""
        raise NotImplementedError

    async def count_stories(
        self,
        *,
        workspace_id: UUID | None = None,
        owner_user_id: UUID | None = None,
        template_id: UUID | None = None,
        status: str | None = None,
    ) -> int:
        """Count stories with filtering."""
        raise NotImplementedError

    # StoryTemplate methods
    async def create_template(self, **kwargs: Any) -> StoryTemplate:
        """Create a new story template."""
        raise NotImplementedError

    async def get_template_by_id(self, template_id: UUID) -> StoryTemplate | None:
        """Get template by ID."""
        raise NotImplementedError

    async def update_template(self, template_id: UUID, **kwargs: Any) -> StoryTemplate | None:
        """Update template by ID."""
        raise NotImplementedError

    async def delete_template(self, template_id: UUID) -> bool:
        """Delete template by ID."""
        raise NotImplementedError

    async def list_templates(
        self,
        *,
        workspace_id: UUID | None = None,
        category: str | None = None,
        is_public: bool | None = None,
        is_system: bool | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[StoryTemplate]:
        """List templates with filtering and pagination."""
        raise NotImplementedError

    async def count_templates(
        self,
        *,
        workspace_id: UUID | None = None,
        category: str | None = None,
        is_public: bool | None = None,
        is_system: bool | None = None,
    ) -> int:
        """Count templates with filtering."""
        raise NotImplementedError

    # StoryCharacter methods
    async def create_character(self, **kwargs: Any) -> StoryCharacter:
        """Create a new story character."""
        raise NotImplementedError

    async def get_character_by_id(self, character_id: UUID) -> StoryCharacter | None:
        """Get character by ID."""
        raise NotImplementedError

    async def update_character(
        self, character_id: UUID, **kwargs: Any
    ) -> StoryCharacter | None:
        """Update character by ID."""
        raise NotImplementedError

    async def delete_character(self, character_id: UUID) -> bool:
        """Delete character by ID."""
        raise NotImplementedError

    async def list_characters(
        self,
        *,
        story_id: UUID | None = None,
        archetype: str | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[StoryCharacter]:
        """List characters with filtering and pagination."""
        raise NotImplementedError

    async def count_characters(
        self,
        *,
        story_id: UUID | None = None,
        archetype: str | None = None,
    ) -> int:
        """Count characters with filtering."""
        raise NotImplementedError

    async def delete_characters_by_story(self, story_id: UUID) -> int:
        """Delete all characters for a story."""
        raise NotImplementedError

    # StoryBeat methods
    async def create_beat(self, **kwargs: Any) -> StoryBeat:
        """Create a new story beat."""
        raise NotImplementedError

    async def get_beat_by_id(self, beat_id: UUID) -> StoryBeat | None:
        """Get beat by ID."""
        raise NotImplementedError

    async def update_beat(self, beat_id: UUID, **kwargs: Any) -> StoryBeat | None:
        """Update beat by ID."""
        raise NotImplementedError

    async def delete_beat(self, beat_id: UUID) -> bool:
        """Delete beat by ID."""
        raise NotImplementedError

    async def list_beats(
        self,
        *,
        story_id: UUID | None = None,
        beat_type: str | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[StoryBeat]:
        """List beats with filtering and pagination."""
        raise NotImplementedError

    async def count_beats(
        self,
        *,
        story_id: UUID | None = None,
        beat_type: str | None = None,
    ) -> int:
        """Count beats with filtering."""
        raise NotImplementedError

    async def reorder_beats(self, story_id: UUID, beat_positions: dict[UUID, int]) -> bool:
        """Reorder beats for a story."""
        raise NotImplementedError

    async def delete_beats_by_story(self, story_id: UUID) -> int:
        """Delete all beats for a story."""
        raise NotImplementedError

    # StoryGeneration methods
    async def create_generation(self, **kwargs: Any) -> StoryGeneration:
        """Create a new story generation."""
        raise NotImplementedError

    async def get_generation_by_id(
        self, generation_id: UUID
    ) -> StoryGeneration | None:
        """Get generation by ID."""
        raise NotImplementedError

    async def update_generation(
        self, generation_id: UUID, **kwargs: Any
    ) -> StoryGeneration | None:
        """Update generation by ID."""
        raise NotImplementedError

    async def delete_generation(self, generation_id: UUID) -> bool:
        """Delete generation by ID."""
        raise NotImplementedError

    async def list_generations(
        self,
        *,
        story_id: UUID | None = None,
        status: str | None = None,
        generation_type: str | None = None,
        job_id: UUID | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[StoryGeneration]:
        """List generations with filtering and pagination."""
        raise NotImplementedError

    async def count_generations(
        self,
        *,
        story_id: UUID | None = None,
        status: str | None = None,
        generation_type: str | None = None,
        job_id: UUID | None = None,
    ) -> int:
        """Count generations with filtering."""
        raise NotImplementedError


class StoryRepository(StoryRepositoryBase):
    """Story repository implementation."""

    def __init__(self, session: AsyncSession):
        self.session = session

    # Story methods
    async def create_story(self, **kwargs: Any) -> Story:
        """Create a new story."""
        story = Story(**kwargs)
        self.session.add(story)
        await self.session.flush()
        await self.session.refresh(story)
        return story

    async def get_story_by_id(self, story_id: UUID) -> Story | None:
        """Get story by ID."""
        result = await self.session.execute(
            select(Story).where(Story.id == str(story_id))
        )
        return result.scalar_one_or_none()

    async def update_story(self, story_id: UUID, **kwargs: Any) -> Story | None:
        """Update story by ID."""
        story = await self.get_story_by_id(story_id)
        if story is None:
            return None
        for key, value in kwargs.items():
            setattr(story, key, value)
        await self.session.flush()
        await self.session.refresh(story)
        return story

    async def delete_story(self, story_id: UUID) -> bool:
        """Delete story by ID."""
        story = await self.get_story_by_id(story_id)
        if story is None:
            return False
        await self.session.delete(story)
        await self.session.flush()
        return True

    async def list_stories(
        self,
        *,
        workspace_id: UUID | None = None,
        owner_user_id: UUID | None = None,
        template_id: UUID | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[Story]:
        """List stories with filtering and pagination."""
        query = select(Story)

        if workspace_id is not None:
            query = query.where(Story.workspace_id == workspace_id)
        if owner_user_id is not None:
            query = query.where(Story.owner_user_id == owner_user_id)
        if template_id is not None:
            query = query.where(Story.template_id == template_id)
        if status is not None:
            query = query.where(Story.status == status)

        if order_by and hasattr(Story, order_by):
            query = query.order_by(getattr(Story, order_by))
        else:
            query = query.order_by(Story.created_at.desc())

        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_stories(
        self,
        *,
        workspace_id: UUID | None = None,
        owner_user_id: UUID | None = None,
        template_id: UUID | None = None,
        status: str | None = None,
    ) -> int:
        """Count stories with filtering."""
        query = select(func.count(Story.id))

        if workspace_id is not None:
            query = query.where(Story.workspace_id == workspace_id)
        if owner_user_id is not None:
            query = query.where(Story.owner_user_id == owner_user_id)
        if template_id is not None:
            query = query.where(Story.template_id == template_id)
        if status is not None:
            query = query.where(Story.status == status)

        result = await self.session.execute(query)
        return result.scalar_one()

    # StoryTemplate methods
    async def create_template(self, **kwargs: Any) -> StoryTemplate:
        """Create a new story template."""
        template = StoryTemplate(**kwargs)
        self.session.add(template)
        await self.session.flush()
        await self.session.refresh(template)
        return template

    async def get_template_by_id(self, template_id: UUID) -> StoryTemplate | None:
        """Get template by ID."""
        result = await self.session.execute(
            select(StoryTemplate).where(StoryTemplate.id == str(template_id))
        )
        return result.scalar_one_or_none()

    async def update_template(
        self, template_id: UUID, **kwargs: Any
    ) -> StoryTemplate | None:
        """Update template by ID."""
        template = await self.get_template_by_id(template_id)
        if template is None:
            return None
        for key, value in kwargs.items():
            setattr(template, key, value)
        await self.session.flush()
        await self.session.refresh(template)
        return template

    async def delete_template(self, template_id: UUID) -> bool:
        """Delete template by ID."""
        template = await self.get_template_by_id(template_id)
        if template is None:
            return False
        await self.session.delete(template)
        await self.session.flush()
        return True

    async def list_templates(
        self,
        *,
        workspace_id: UUID | None = None,
        category: str | None = None,
        is_public: bool | None = None,
        is_system: bool | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[StoryTemplate]:
        """List templates with filtering and pagination."""
        query = select(StoryTemplate)

        if workspace_id is not None:
            query = query.where(StoryTemplate.workspace_id == workspace_id)
        if category is not None:
            query = query.where(StoryTemplate.category == category)
        if is_public is not None:
            query = query.where(StoryTemplate.is_public == is_public)
        if is_system is not None:
            query = query.where(StoryTemplate.is_system == is_system)

        if order_by and hasattr(StoryTemplate, order_by):
            query = query.order_by(getattr(StoryTemplate, order_by))
        else:
            query = query.order_by(StoryTemplate.created_at.desc())

        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_templates(
        self,
        *,
        workspace_id: UUID | None = None,
        category: str | None = None,
        is_public: bool | None = None,
        is_system: bool | None = None,
    ) -> int:
        """Count templates with filtering."""
        query = select(func.count(StoryTemplate.id))

        if workspace_id is not None:
            query = query.where(StoryTemplate.workspace_id == workspace_id)
        if category is not None:
            query = query.where(StoryTemplate.category == category)
        if is_public is not None:
            query = query.where(StoryTemplate.is_public == is_public)
        if is_system is not None:
            query = query.where(StoryTemplate.is_system == is_system)

        result = await self.session.execute(query)
        return result.scalar_one()

    # StoryCharacter methods
    async def create_character(self, **kwargs: Any) -> StoryCharacter:
        """Create a new story character."""
        character = StoryCharacter(**kwargs)
        self.session.add(character)
        await self.session.flush()
        await self.session.refresh(character)
        return character

    async def get_character_by_id(self, character_id: UUID) -> StoryCharacter | None:
        """Get character by ID."""
        result = await self.session.execute(
            select(StoryCharacter).where(StoryCharacter.id == str(character_id))
        )
        return result.scalar_one_or_none()

    async def update_character(
        self, character_id: UUID, **kwargs: Any
    ) -> StoryCharacter | None:
        """Update character by ID."""
        character = await self.get_character_by_id(character_id)
        if character is None:
            return None
        for key, value in kwargs.items():
            setattr(character, key, value)
        await self.session.flush()
        await self.session.refresh(character)
        return character

    async def delete_character(self, character_id: UUID) -> bool:
        """Delete character by ID."""
        character = await self.get_character_by_id(character_id)
        if character is None:
            return False
        await self.session.delete(character)
        await self.session.flush()
        return True

    _UNSET = object()

    async def list_characters(
        self,
        *,
        story_id: UUID | None = _UNSET,
        workspace_id: UUID | None = None,
        is_library: bool | None = None,
        role: str | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[StoryCharacter]:
        """List characters with filtering and pagination.

        Args:
            story_id: Filter by story_id (for story-scoped characters). Pass None for library characters.
            workspace_id: Filter by workspace_id (for workspace isolation)
            is_library: If True, only return library characters (story_id IS NULL).
                       If False, only return story characters (story_id IS NOT NULL).
                       If None (default), no story_id filter applied unless story_id is explicitly None.
            role: Filter by role
            skip: Pagination offset
            limit: Pagination limit
            order_by: Field to order by
        """
        query = select(StoryCharacter)

        # Handle story_id filtering: explicitly passed None means library, UUID means story, not passed means all
        if story_id is not self._UNSET:
            if story_id is None:
                query = query.where(StoryCharacter.story_id.is_(None))
            else:
                query = query.where(StoryCharacter.story_id == str(story_id))
        elif is_library is True:
            query = query.where(StoryCharacter.story_id.is_(None))
        elif is_library is False:
            query = query.where(StoryCharacter.story_id.is_not(None))

        if workspace_id is not None:
            query = query.where(StoryCharacter.workspace_id == str(workspace_id))
        if role is not None:
            query = query.where(StoryCharacter.role == role)

        if order_by and hasattr(StoryCharacter, order_by):
            query = query.order_by(getattr(StoryCharacter, order_by))
        else:
            query = query.order_by(StoryCharacter.created_at.desc())

        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_characters(
        self,
        *,
        story_id: UUID | None = _UNSET,
        workspace_id: UUID | None = None,
        is_library: bool | None = None,
        role: str | None = None,
    ) -> int:
        """Count characters with filtering."""
        query = select(func.count(StoryCharacter.id))

        # Handle story_id filtering: explicitly passed None means library, UUID means story, not passed means all
        if story_id is not self._UNSET:
            if story_id is None:
                query = query.where(StoryCharacter.story_id.is_(None))
            else:
                query = query.where(StoryCharacter.story_id == str(story_id))
        elif is_library is True:
            query = query.where(StoryCharacter.story_id.is_(None))
        elif is_library is False:
            query = query.where(StoryCharacter.story_id.is_not(None))

        if workspace_id is not None:
            query = query.where(StoryCharacter.workspace_id == str(workspace_id))
        if role is not None:
            query = query.where(StoryCharacter.role == role)

        result = await self.session.execute(query)
        return result.scalar_one()

    async def delete_characters_by_story(self, story_id: UUID) -> int:
        """Delete all characters for a story."""
        result = await self.session.execute(
            select(StoryCharacter).where(StoryCharacter.story_id == str(story_id))
        )
        characters = result.scalars().all()
        for character in characters:
            await self.session.delete(character)
        await self.session.flush()
        return len(characters)

    async def get_characters_by_workspace(self, workspace_id: UUID, skip: int = 0, limit: int = 20) -> list[StoryCharacter]:
            """Get all characters in a workspace (library characters only - story_id is NULL)."""
            return await self.list_characters(workspace_id=workspace_id, is_library=True, skip=skip, limit=limit)

    async def get_characters_by_story(self, story_id: UUID, skip: int = 0, limit: int = 20) -> list[StoryCharacter]:
        """Get all characters for a story."""
        return await self.list_characters(story_id=story_id, skip=skip, limit=limit)

    async def add_character_to_story(self, story_id: UUID, character_id: UUID) -> StoryCharacter | None:
        """Add a library character to a story (creates a copy)."""
        character = await self.get_character_by_id(character_id)
        if character is None:
            return None

        # Get story to verify workspace match
        story = await self.get_story_by_id(story_id)
        if story is None:
            return None

        # Verify workspace match
        if character.workspace_id != story.workspace_id:
            return None

        # Create a copy for the story
        new_character = StoryCharacter(
            story_id=str(story_id),
            workspace_id=character.workspace_id,
            name=character.name,
            role=character.role,
            description=character.description,
            traits=character.traits,
            voice_reference_key=character.voice_reference_key,
            visual_reference_key=character.visual_reference_key,
            metadata=character.metadata,
        )
        self.session.add(new_character)
        await self.session.flush()
        await self.session.refresh(new_character)
        return new_character

    async def remove_character_from_story(self, story_id: UUID, character_id: UUID) -> bool:
        """Remove a character from a story."""
        result = await self.session.execute(
            select(StoryCharacter).where(
                StoryCharacter.id == str(character_id),
                StoryCharacter.story_id == str(story_id)
            )
        )
        character = result.scalar_one_or_none()
        if character is None:
            return False
        await self.session.delete(character)
        await self.session.flush()
        return True

    # StoryBeat methods
    async def create_beat(self, **kwargs: Any) -> StoryBeat:
        """Create a new story beat."""
        beat = StoryBeat(**kwargs)
        self.session.add(beat)
        await self.session.flush()
        await self.session.refresh(beat)
        return beat

    async def get_beat_by_id(self, beat_id: UUID) -> StoryBeat | None:
        """Get beat by ID."""
        result = await self.session.execute(
            select(StoryBeat).where(StoryBeat.id == str(beat_id))
        )
        return result.scalar_one_or_none()

    async def get_beats_by_story(self, story_id: UUID, skip: int = 0, limit: int = 100) -> list[StoryBeat]:
        """Get all beats for a story, ordered by position."""
        return await self.list_beats(story_id=story_id, skip=skip, limit=limit, order_by="position")

    async def update_beat(self, beat_id: UUID, **kwargs: Any) -> StoryBeat | None:
        """Update beat by ID."""
        beat = await self.get_beat_by_id(beat_id)
        if beat is None:
            return None
        for key, value in kwargs.items():
            setattr(beat, key, value)
        await self.session.flush()
        await self.session.refresh(beat)
        return beat

    async def delete_beat(self, beat_id: UUID) -> bool:
        """Delete beat by ID."""
        beat = await self.get_beat_by_id(beat_id)
        if beat is None:
            return False
        await self.session.delete(beat)
        await self.session.flush()
        return True

    async def list_beats(
        self,
        *,
        story_id: UUID | None = None,
        beat_type: str | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[StoryBeat]:
        """List beats with filtering and pagination."""
        query = select(StoryBeat)

        if story_id is not None:
            query = query.where(StoryBeat.story_id == str(story_id))
        if beat_type is not None:
            query = query.where(StoryBeat.beat_type == beat_type)

        if order_by and hasattr(StoryBeat, order_by):
            query = query.order_by(getattr(StoryBeat, order_by))
        else:
            query = query.order_by(StoryBeat.position, StoryBeat.created_at)

        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_beats(
        self,
        *,
        story_id: UUID | None = None,
        beat_type: str | None = None,
    ) -> int:
        """Count beats with filtering."""
        query = select(func.count(StoryBeat.id))

        if story_id is not None:
            query = query.where(StoryBeat.story_id == str(story_id))
        if beat_type is not None:
            query = query.where(StoryBeat.beat_type == beat_type)

        result = await self.session.execute(query)
        return result.scalar_one()

    async def reorder_beats(self, story_id: UUID, beat_positions: dict[UUID, int] | dict[str, int]) -> bool:
        """Reorder beats for a story.

        Handles partial reorders by:
        1. Applying explicit new positions for provided beats
        2. Shifting other beats to fill gaps and maintain sequential ordering
        Uses 1-based position indexing to match common conventions.

        Uses a two-phase approach to avoid unique constraint violations:
            Phase 1: Move ALL beats to temporary negative positions
            Phase 2: Move ALL beats to their final positions

        Accepts beat_positions with either UUID or string keys for flexibility.
        """
        # Get all beats for the story
        beats = await self.get_beats_by_story(str(story_id))
        if not beats:
            return True

        # Create a mapping of beat_id (string) to beat object
        beat_map = {beat.id: beat for beat in beats}

        # Normalize beat_positions keys to strings for consistent lookup
        normalized_positions: dict[str, int] = {}
        for beat_id, position in beat_positions.items():
            normalized_positions[str(beat_id)] = position

        # Track which positions are explicitly assigned
        assigned_positions = set(normalized_positions.values())

        # Phase 1: Move ALL beats to temporary negative positions
        # This avoids unique constraint violations during the transition
        temp_offset = -1000000  # Large negative offset
        for i, beat in enumerate(beats):
            beat.position = temp_offset - i

        # Flush to apply temporary positions
        await self.session.flush()

        # Phase 2: Apply final positions to ALL beats
        # First pass: apply explicit positions for provided beats
        for beat_id_str, new_position in normalized_positions.items():
            if beat_id_str in beat_map:
                beat_map[beat_id_str].position = new_position

        # Second pass: assign positions to beats not in normalized_positions
        # Fill in gaps starting from position 1 (1-based indexing)
        current_position = 1
        for beat in beats:
            if beat.id not in normalized_positions:
                # Find next available position
                while current_position in assigned_positions:
                    current_position += 1
                beat.position = current_position
                assigned_positions.add(current_position)
                current_position += 1

        await self.session.flush()
        return True

    async def delete_beats_by_story(self, story_id: UUID) -> int:
        """Delete all beats for a story."""
        result = await self.session.execute(
            select(StoryBeat).where(StoryBeat.story_id == str(story_id))
        )
        beats = result.scalars().all()
        for beat in beats:
            await self.session.delete(beat)
        await self.session.flush()
        return len(beats)

    async def get_media_asset_by_id(self, asset_id: UUID) -> MediaAsset | None:
        """Get media asset by ID."""
        result = await self.session.execute(
            select(MediaAsset).where(MediaAsset.id == str(asset_id))
        )
        return result.scalar_one_or_none()

    async def link_candidate_to_beat(self, beat_id: UUID, candidate_id: UUID) -> StoryBeat | None:
        """Link a candidate media asset to a beat."""
        beat = await self.get_beat_by_id(beat_id)
        if beat is None:
            return None
        beat.candidate_id = str(candidate_id)
        await self.session.flush()
        await self.session.refresh(beat)
        return beat

    async def unlink_candidate_from_beat(self, beat_id: UUID) -> StoryBeat | None:
        """Unlink a candidate media asset from a beat.
        
        Returns the beat with candidate_id set to None.
        If beat has no candidate, returns the beat unchanged.
        Returns None only if beat is not found.
        """
        beat = await self.get_beat_by_id(beat_id)
        if beat is None:
            return None
        # Unlink candidate (even if already None, return beat for consistency)
        beat.candidate_id = None
        await self.session.flush()
        await self.session.refresh(beat)
        return beat

    # StoryGeneration methods
    async def create_generation(self, **kwargs: Any) -> StoryGeneration:
        """Create a new story generation."""
        generation = StoryGeneration(**kwargs)
        self.session.add(generation)
        await self.session.flush()
        await self.session.refresh(generation)
        return generation

    async def get_generation_by_id(
        self, generation_id: UUID
    ) -> StoryGeneration | None:
        """Get generation by ID."""
        result = await self.session.execute(
            select(StoryGeneration).where(StoryGeneration.id == generation_id)
        )
        return result.scalar_one_or_none()

    async def update_generation(
        self, generation_id: UUID, **kwargs: Any
    ) -> StoryGeneration | None:
        """Update generation by ID."""
        generation = await self.get_generation_by_id(generation_id)
        if generation is None:
            return None
        for key, value in kwargs.items():
            setattr(generation, key, value)
        await self.session.flush()
        await self.session.refresh(generation)
        return generation

    async def delete_generation(self, generation_id: UUID) -> bool:
        """Delete generation by ID."""
        generation = await self.get_generation_by_id(generation_id)
        if generation is None:
            return False
        await self.session.delete(generation)
        await self.session.flush()
        return True

    async def list_generations(
        self,
        *,
        story_id: UUID | None = None,
        status: str | None = None,
        generation_type: str | None = None,
        job_id: UUID | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[StoryGeneration]:
        """List generations with filtering and pagination."""
        query = select(StoryGeneration)

        if story_id is not None:
            query = query.where(StoryGeneration.story_id == str(story_id))
        if status is not None:
            query = query.where(StoryGeneration.status == status)
        if generation_type is not None:
            query = query.where(StoryGeneration.generation_type == generation_type)
        if job_id is not None:
            query = query.where(StoryGeneration.job_id == job_id)

        if order_by and hasattr(StoryGeneration, order_by):
            query = query.order_by(getattr(StoryGeneration, order_by))
        else:
            query = query.order_by(StoryGeneration.created_at.desc())

        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_generations(
        self,
        *,
        story_id: UUID | None = None,
        status: str | None = None,
        generation_type: str | None = None,
        job_id: UUID | None = None,
    ) -> int:
        """Count generations with filtering."""
        query = select(func.count(StoryGeneration.id))

        if story_id is not None:
            query = query.where(StoryGeneration.story_id == str(story_id))
        if status is not None:
            query = query.where(StoryGeneration.status == status)
        if generation_type is not None:
            query = query.where(StoryGeneration.generation_type == generation_type)
        if job_id is not None:
            query = query.where(StoryGeneration.job_id == job_id)

        result = await self.session.execute(query)
        return result.scalar_one()