"""Unit tests for StoryCharacter repository methods."""

import pytest
from uuid import uuid4
from datetime import datetime, UTC

from app.db.models import Story, StoryTemplate, StoryCharacter
from app.repositories.story_repository import StoryRepository


@pytest.fixture
async def repo(db_session):
    """Create a StoryRepository instance."""
    return StoryRepository(db_session)


@pytest.fixture
async def sample_template(db_session):
    """Create a sample story template."""
    template = StoryTemplate(
        id=str(uuid4()),
        workspace_id=None,
        name="Test Template",
        description="A test template",
        category="screenplay",
        structure={"acts": 3, "beats": []},
        default_characters=[],
        default_beats=[],
        is_public=False,
        is_system=True,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db_session.add(template)
    await db_session.commit()
    await db_session.refresh(template)
    return template


@pytest.fixture
async def sample_story(db_session, sample_template):
    """Create a sample story."""
    story = Story(
        id=str(uuid4()),
        workspace_id="test-workspace",
        owner_user_id="test-user",
        template_id=sample_template.id,
        title="Test Story",
        logline="A test story",
        genre="screenplay",
        story_metadata={},
        status="draft",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db_session.add(story)
    await db_session.commit()
    await db_session.refresh(story)
    return story


class TestCharacterRepository:
    """Tests for StoryCharacter repository operations."""

    # =========================================================================
    # Workspace Library Character Tests
    # =========================================================================

    async def test_get_characters_by_workspace_empty(self, repo):
        """Test getting workspace characters when library is empty."""
        characters = await repo.get_characters_by_workspace("empty-workspace")
        assert characters == []

    async def test_create_library_character(self, repo):
        """Test creating a character in the workspace library."""
        character = await repo.create_character(
            workspace_id="test-workspace",
            story_id=None,  # Library character
            name="Library Hero",
            role="protagonist",
            description="A hero in the library",
            traits={"age": 30, "occupation": "detective", "skills": ["deduction", "combat"]},
            voice_reference_key="s3://bucket/voice.mp3",
            visual_reference_key="s3://bucket/image.jpg",
            metadata={"source": "library", "version": 1},
        )
        
        assert character.id is not None
        assert character.name == "Library Hero"
        assert character.role == "protagonist"
        assert character.workspace_id == "test-workspace"
        assert character.story_id is None
        assert character.description == "A hero in the library"
        assert character.traits == {"age": 30, "occupation": "detective", "skills": ["deduction", "combat"]}
        assert character.voice_reference_key == "s3://bucket/voice.mp3"
        assert character.visual_reference_key == "s3://bucket/image.jpg"
        assert character.metadata == {"source": "library", "version": 1}

    async def test_get_characters_by_workspace(self, repo):
        """Test getting all characters in a workspace library."""
        await repo.create_character(
            workspace_id="test-workspace",
            story_id=None,
            name="Library Character 1",
            role="protagonist",
        )
        await repo.create_character(
            workspace_id="test-workspace",
            story_id=None,
            name="Library Character 2",
            role="antagonist",
        )
        await repo.create_character(
            workspace_id="test-workspace",
            story_id=None,
            name="Library Character 3",
            role="supporting",
        )
        
        characters = await repo.get_characters_by_workspace("test-workspace")
        
        assert len(characters) == 3
        assert all(c.workspace_id == "test-workspace" for c in characters)
        assert all(c.story_id is None for c in characters)
        names = {c.name for c in characters}
        assert names == {"Library Character 1", "Library Character 2", "Library Character 3"}

    async def test_get_characters_by_workspace_isolated(self, repo):
        """Test that workspace libraries are isolated."""
        await repo.create_character(
            workspace_id="workspace-a",
            story_id=None,
            name="Workspace A Character",
        )
        await repo.create_character(
            workspace_id="workspace-b",
            story_id=None,
            name="Workspace B Character",
        )
        
        chars_a = await repo.get_characters_by_workspace("workspace-a")
        chars_b = await repo.get_characters_by_workspace("workspace-b")
        
        assert len(chars_a) == 1
        assert chars_a[0].name == "Workspace A Character"
        assert len(chars_b) == 1
        assert chars_b[0].name == "Workspace B Character"

    # =========================================================================
    # Story-Scoped Character Tests
    # =========================================================================

    async def test_get_characters_by_story_empty(self, repo, sample_story):
        """Test getting story characters when none exist."""
        characters = await repo.get_characters_by_story(str(sample_story.id))
        assert characters == []

    async def test_create_story_character(self, repo, sample_story):
        """Test creating a story-scoped character."""
        character = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="Story Hero",
            role="protagonist",
            description="The main character of this story",
            traits={"age": 25, "background": "orphan"},
        )
        
        assert character.id is not None
        assert character.name == "Story Hero"
        assert character.role == "protagonist"
        assert character.workspace_id == sample_story.workspace_id
        assert character.story_id == str(sample_story.id)
        assert character.traits == {"age": 25, "background": "orphan"}

    async def test_get_characters_by_story(self, repo, sample_story):
        """Test getting all characters for a story."""
        await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="Story Character 1",
            role="protagonist",
        )
        await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="Story Character 2",
            role="antagonist",
        )
        
        characters = await repo.get_characters_by_story(str(sample_story.id))
        
        assert len(characters) == 2
        assert all(c.story_id == str(sample_story.id) for c in characters)
        names = {c.name for c in characters}
        assert names == {"Story Character 1", "Story Character 2"}

    async def test_character_isolation_story_vs_library(self, repo, sample_story):
        """Test that library and story characters are properly separated."""
        # Create library character
        lib_char = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=None,
            name="Library Character",
        )
        
        # Create story character
        story_char = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="Story Character",
        )
        
        # Library query should only return library character
        lib_chars = await repo.get_characters_by_workspace(sample_story.workspace_id)
        assert len(lib_chars) == 1
        assert lib_chars[0].id == lib_char.id
        
        # Story query should only return story character
        story_chars = await repo.get_characters_by_story(str(sample_story.id))
        assert len(story_chars) == 1
        assert story_chars[0].id == story_char.id

    # =========================================================================
    # Update Character Tests
    # =========================================================================

    async def test_update_character(self, repo, sample_story):
        """Test updating a character."""
        character = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="Original Name",
            role="supporting",
            description="Original description",
            traits={"trait1": "value1"},
        )
        
        updated = await repo.update_character(
            character_id=str(character.id),
            name="Updated Name",
            role="protagonist",
            description="Updated description",
            traits={"trait2": "value2", "trait3": "value3"},
            voice_reference_key="s3://new-voice.mp3",
        )
        
        assert updated is not None
        assert updated.id == character.id
        assert updated.name == "Updated Name"
        assert updated.role == "protagonist"
        assert updated.description == "Updated description"
        assert updated.traits == {"trait2": "value2", "trait3": "value3"}
        assert updated.voice_reference_key == "s3://new-voice.mp3"

    async def test_update_character_partial(self, repo, sample_story):
        """Test partial update of a character."""
        character = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="Original Name",
            role="supporting",
            traits={"existing": "trait"},
        )
        
        # Only update name
        updated = await repo.update_character(
            character_id=str(character.id),
            name="New Name Only",
        )
        
        assert updated is not None
        assert updated.name == "New Name Only"
        assert updated.role == "supporting"  # Unchanged
        assert updated.traits == {"existing": "trait"}  # Unchanged

    async def test_update_character_not_found(self, repo):
        """Test updating a non-existent character."""
        updated = await repo.update_character(
            character_id=str(uuid4()),
            name="Won't work",
        )
        assert updated is None

    async def test_update_library_character(self, repo):
        """Test updating a library character."""
        character = await repo.create_character(
            workspace_id="test-workspace",
            story_id=None,
            name="Library Character",
            role="protagonist",
        )
        
        updated = await repo.update_character(
            character_id=str(character.id),
            name="Updated Library Character",
            role="antagonist",
        )
        
        assert updated is not None
        assert updated.name == "Updated Library Character"
        assert updated.role == "antagonist"
        assert updated.story_id is None  # Still a library character

    # =========================================================================
    # Delete Character Tests
    # =========================================================================

    async def test_delete_character(self, repo, sample_story):
        """Test deleting a character."""
        character = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="To Delete",
        )
        
        result = await repo.delete_character(str(character.id))
        assert result is True
        
        # Verify it's gone from story
        chars = await repo.get_characters_by_story(str(sample_story.id))
        assert len(chars) == 0

    async def test_delete_library_character(self, repo):
        """Test deleting a library character."""
        character = await repo.create_character(
            workspace_id="test-workspace",
            story_id=None,
            name="To Delete",
        )
        
        result = await repo.delete_character(str(character.id))
        assert result is True
        
        # Verify it's gone from library
        chars = await repo.get_characters_by_workspace("test-workspace")
        assert len(chars) == 0

    async def test_delete_character_not_found(self, repo):
        """Test deleting a non-existent character."""
        result = await repo.delete_character(str(uuid4()))
        assert result is False

    # =========================================================================
    # Add Character to Story Tests
    # =========================================================================

    async def test_add_character_to_story_from_library(self, repo, sample_story):
        """Test adding a library character to a story."""
        # Create library character
        lib_char = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=None,
            name="Library Hero",
            role="protagonist",
            description="From the library",
            traits={"source": "library"},
        )
        
        # Add to story
        story_char = await repo.add_character_to_story(str(sample_story.id), str(lib_char.id))
        
        assert story_char is not None
        assert story_char.id != lib_char.id  # New copy created
        assert story_char.name == "Library Hero"
        assert story_char.role == "protagonist"
        assert story_char.description == "From the library"
        assert story_char.traits == {"source": "library"}
        assert story_char.story_id == str(sample_story.id)
        assert story_char.workspace_id == sample_story.workspace_id
        
        # Original library character should still exist
        lib_chars = await repo.get_characters_by_workspace(sample_story.workspace_id)
        assert len(lib_chars) == 1
        assert lib_chars[0].id == lib_char.id
        
        # Story should now have the character
        story_chars = await repo.get_characters_by_story(str(sample_story.id))
        assert len(story_chars) == 1
        assert story_chars[0].id == story_char.id

    async def test_add_character_to_story_not_found(self, repo, sample_story):
        """Test adding a non-existent library character to a story."""
        result = await repo.add_character_to_story(str(sample_story.id), str(uuid4()))
        assert result is None

    async def test_add_character_to_story_wrong_workspace(self, repo, sample_story):
        """Test adding a character from a different workspace."""
        # Create character in different workspace
        other_char = await repo.create_character(
            workspace_id="other-workspace",
            story_id=None,
            name="Other Workspace Character",
        )
        
        result = await repo.add_character_to_story(str(sample_story.id), str(other_char.id))
        assert result is None  # Should fail due to workspace mismatch

    # =========================================================================
    # Remove Character from Story Tests
    # =========================================================================

    async def test_remove_character_from_story(self, repo, sample_story):
        """Test removing a character from a story."""
        character = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="Story Character",
        )
        
        result = await repo.remove_character_from_story(str(sample_story.id), str(character.id))
        assert result is True
        
        # Verify removed from story
        story_chars = await repo.get_characters_by_story(str(sample_story.id))
        assert len(story_chars) == 0
        
        # Character should be deleted (not moved back to library)
        char = await repo.get_character_by_id(str(character.id))
        # Note: Current implementation deletes the character, not just removes from story
        # This is the expected behavior per the remove_character_from_story method

    async def test_remove_character_from_story_not_found(self, repo, sample_story):
        """Test removing a non-existent character from a story."""
        result = await repo.remove_character_from_story(str(sample_story.id), str(uuid4()))
        assert result is False

    async def test_remove_library_character_from_story_fails(self, repo, sample_story):
        """Test that removing a library character from a story fails."""
        lib_char = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=None,
            name="Library Character",
        )
        
        # This should fail because the character isn't in the story
        result = await repo.remove_character_from_story(str(sample_story.id), str(lib_char.id))
        assert result is False

    # =========================================================================
    # Character Traits JSONB Tests
    # =========================================================================

    async def test_character_traits_complex_json(self, repo, sample_story):
        """Test character traits with complex nested JSON."""
        complex_traits = {
            "physical": {
                "height": "6ft",
                "weight": "180lbs",
                "hair_color": "brown",
                "eye_color": "blue",
            },
            "psychological": {
                "personality": ["INTJ", "analytical", "introverted"],
                "fears": ["failure", "abandonment"],
                "desires": ["knowledge", "justice"],
            },
            "skills": [
                {"name": "combat", "level": "expert"},
                {"name": "investigation", "level": "master"},
            ],
            "relationships": {
                "mentor": "Old Master",
                "rival": "Dark Knight",
            },
            "metadata": {
                "created_by": "user123",
                "version": 2,
                "tags": ["main", "complex"],
            },
        }
        
        character = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="Complex Character",
            traits=complex_traits,
        )
        
        assert character.traits == complex_traits
        
        # Update with new complex traits
        updated_traits = {
            **complex_traits,
            "psychological": {
                **complex_traits["psychological"],
                "fears": ["failure", "abandonment", "betrayal"],
            },
        }
        
        updated = await repo.update_character(
            character_id=str(character.id),
            traits=updated_traits,
        )
        
        assert updated.traits == updated_traits
        assert len(updated.traits["psychological"]["fears"]) == 3

    async def test_character_traits_empty_and_null(self, repo, sample_story):
        """Test character with empty traits and null traits."""
        # Empty traits
        char1 = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="Empty Traits",
            traits={},
        )
        assert char1.traits == {}
        
        # Null traits (default)
        char2 = await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="Null Traits",
        )
        assert char2.traits == {}

    # =========================================================================
    # List and Count Tests (existing methods)
    # =========================================================================

    async def test_list_characters_with_workspace_filter(self, repo, sample_story):
        """Test list_characters with workspace_id filter."""
        # Create library character
        await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=None,
            name="Lib Char",
        )
        # Create story character
        await repo.create_character(
            workspace_id=sample_story.workspace_id,
            story_id=str(sample_story.id),
            name="Story Char",
        )
        
        # List all in workspace (includes both library and story)
        all_chars = await repo.list_characters(workspace_id=sample_story.workspace_id)
        assert len(all_chars) == 2
        
        # List only library
        lib_chars = await repo.list_characters(workspace_id=sample_story.workspace_id, story_id=None)
        assert len(lib_chars) == 1
        assert lib_chars[0].name == "Lib Char"
        
        # List only story
        story_chars = await repo.list_characters(workspace_id=sample_story.workspace_id, story_id=str(sample_story.id))
        assert len(story_chars) == 1
        assert story_chars[0].name == "Story Char"

    async def test_count_characters(self, repo, sample_story):
        """Test count_characters method."""
        await repo.create_character(workspace_id=sample_story.workspace_id, story_id=None, name="Lib 1")
        await repo.create_character(workspace_id=sample_story.workspace_id, story_id=None, name="Lib 2")
        await repo.create_character(workspace_id=sample_story.workspace_id, story_id=str(sample_story.id), name="Story 1")
        
        total = await repo.count_characters(workspace_id=sample_story.workspace_id)
        assert total == 3
        
        lib_count = await repo.count_characters(workspace_id=sample_story.workspace_id, story_id=None)
        assert lib_count == 2
        
        story_count = await repo.count_characters(workspace_id=sample_story.workspace_id, story_id=str(sample_story.id))
        assert story_count == 1