"""Unit tests for StoryBeat repository methods."""

import pytest
from uuid import uuid4
from datetime import datetime, UTC

from app.db.models import Story, StoryTemplate, StoryBeat, MediaAsset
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


@pytest.fixture
async def sample_candidate(db_session):
    """Create a sample media asset for candidate linking."""
    from app.db.models import SourceRecord
    
    # First create a source record
    source = SourceRecord(
        id=str(uuid4()),
        workspace_id="test-workspace",
        source_type="upload",
        title="Test Video",
        status="completed",
        original_metadata={},
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)
    
    candidate = MediaAsset(
        id=str(uuid4()),
        workspace_id="test-workspace",
        source_id=source.id,
        storage_key="s3://test-bucket/video.mp4",
        checksum="abc123",
        container="mp4",
        video_codec="h264",
        duration_ms=60000,
        width=1920,
        height=1080,
        asset_role="original",
        validation_status="completed",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db_session.add(candidate)
    await db_session.commit()
    await db_session.refresh(candidate)
    return candidate


class TestBeatRepository:
    """Tests for StoryBeat repository operations."""

    async def test_get_beats_by_story_empty(self, repo, sample_story):
        """Test getting beats for a story with no beats."""
        beats = await repo.get_beats_by_story(str(sample_story.id))
        assert beats == []

    async def test_create_beat(self, repo, sample_story):
        """Test creating a beat."""
        beat = await repo.create_beat(
            story_id=str(sample_story.id),
            position=1,
            beat_type="scene",
            title="Opening Scene",
            description="The story begins",
            content="Establish the world and characters",
            characters=["Hero", "Villain"],
            location="New York City",
            time_of_day="Morning",
            duration_estimate_minutes=5,
            candidate_id=None,
            metadata={"notes": "Important setup beat"},
        )
        
        assert beat.id is not None
        assert beat.title == "Opening Scene"
        assert beat.position == 1
        assert beat.beat_type == "scene"
        assert beat.story_id == str(sample_story.id)
        assert beat.description == "The story begins"
        assert beat.content == "Establish the world and characters"
        assert beat.characters == ["Hero", "Villain"]
        assert beat.location == "New York City"
        assert beat.time_of_day == "Morning"
        assert beat.duration_estimate_minutes == 5
        assert beat.candidate_id is None
        assert beat.metadata == {"notes": "Important setup beat"}

    async def test_create_beat_with_candidate(self, repo, sample_story, sample_candidate):
        """Test creating a beat with a candidate linked."""
        beat = await repo.create_beat(
            story_id=str(sample_story.id),
            position=1,
            beat_type="scene",
            title="Opening Scene",
            candidate_id=str(sample_candidate.id),
        )
        
        assert beat.candidate_id == str(sample_candidate.id)

    async def test_get_beats_by_story_ordered(self, repo, sample_story):
        """Test getting beats ordered by position."""
        # Create beats out of order
        await repo.create_beat(story_id=str(sample_story.id), position=3, beat_type="scene", title="Beat 3")
        await repo.create_beat(story_id=str(sample_story.id), position=1, beat_type="scene", title="Beat 1")
        await repo.create_beat(story_id=str(sample_story.id), position=2, beat_type="scene", title="Beat 2")
        
        beats = await repo.get_beats_by_story(str(sample_story.id))
        
        assert len(beats) == 3
        assert beats[0].position == 1
        assert beats[0].title == "Beat 1"
        assert beats[1].position == 2
        assert beats[1].title == "Beat 2"
        assert beats[2].position == 3
        assert beats[2].title == "Beat 3"

    async def test_get_beat_by_id(self, repo, sample_story):
        """Test getting a beat by ID."""
        created = await repo.create_beat(
            story_id=str(sample_story.id),
            position=1,
            beat_type="scene",
            title="Test Beat",
        )
        
        beat = await repo.get_beat_by_id(str(created.id))
        
        assert beat is not None
        assert beat.id == created.id
        assert beat.title == "Test Beat"

    async def test_get_beat_by_id_not_found(self, repo):
        """Test getting a non-existent beat."""
        beat = await repo.get_beat_by_id(str(uuid4()))
        assert beat is None

    async def test_update_beat(self, repo, sample_story):
        """Test updating a beat."""
        created = await repo.create_beat(
            story_id=str(sample_story.id),
            position=1,
            beat_type="scene",
            title="Original Title",
            description="Original description",
        )
        
        updated = await repo.update_beat(
            beat_id=str(created.id),
            title="Updated Title",
            description="Updated description",
            beat_type="sequence",
            position=2,
            duration_estimate_minutes=10,
        )
        
        assert updated is not None
        assert updated.id == created.id
        assert updated.title == "Updated Title"
        assert updated.description == "Updated description"
        assert updated.beat_type == "sequence"
        assert updated.position == 2
        assert updated.duration_estimate_minutes == 10

    async def test_update_beat_partial(self, repo, sample_story):
        """Test partial update of a beat."""
        created = await repo.create_beat(
            story_id=str(sample_story.id),
            position=1,
            beat_type="scene",
            title="Original Title",
            description="Original description",
            duration_estimate_minutes=5,
        )
        
        # Only update title
        updated = await repo.update_beat(
            beat_id=str(created.id),
            title="New Title Only",
        )
        
        assert updated is not None
        assert updated.title == "New Title Only"
        assert updated.description == "Original description"  # Unchanged
        assert updated.duration_estimate_minutes == 5  # Unchanged

    async def test_update_beat_not_found(self, repo):
        """Test updating a non-existent beat."""
        updated = await repo.update_beat(
            beat_id=str(uuid4()),
            title="Won't work",
        )
        assert updated is None

    async def test_delete_beat(self, repo, sample_story):
        """Test deleting a beat."""
        created = await repo.create_beat(
            story_id=str(sample_story.id),
            position=1,
            beat_type="scene",
            title="To Delete",
        )
        
        result = await repo.delete_beat(str(created.id))
        assert result is True
        
        # Verify it's gone
        beat = await repo.get_beat_by_id(str(created.id))
        assert beat is None

    async def test_delete_beat_not_found(self, repo):
        """Test deleting a non-existent beat."""
        result = await repo.delete_beat(str(uuid4()))
        assert result is False

    async def test_reorder_beats(self, repo, sample_story):
        """Test reordering beats."""
        # Create 3 beats
        beat1 = await repo.create_beat(story_id=str(sample_story.id), position=1, beat_type="scene", title="Beat 1")
        beat2 = await repo.create_beat(story_id=str(sample_story.id), position=2, beat_type="scene", title="Beat 2")
        beat3 = await repo.create_beat(story_id=str(sample_story.id), position=3, beat_type="scene", title="Beat 3")
        
        # Reorder: 3, 1, 2
        new_positions = {
            beat3.id: 1,
            beat1.id: 2,
            beat2.id: 3,
        }
        await repo.reorder_beats(str(sample_story.id), new_positions)
        
        # Verify new order
        beats = await repo.get_beats_by_story(str(sample_story.id))
        assert len(beats) == 3
        assert beats[0].id == beat3.id
        assert beats[0].position == 1
        assert beats[1].id == beat1.id
        assert beats[1].position == 2
        assert beats[2].id == beat2.id
        assert beats[2].position == 3

    async def test_reorder_beats_partial(self, repo, sample_story):
        """Test reordering only some beats."""
        beat1 = await repo.create_beat(story_id=str(sample_story.id), position=1, beat_type="scene", title="Beat 1")
        beat2 = await repo.create_beat(story_id=str(sample_story.id), position=2, beat_type="scene", title="Beat 2")
        beat3 = await repo.create_beat(story_id=str(sample_story.id), position=3, beat_type="scene", title="Beat 3")
        
        # Only move beat3 to position 1
        new_positions = {beat3.id: 1}
        await repo.reorder_beats(str(sample_story.id), new_positions)
        
        beats = await repo.get_beats_by_story(str(sample_story.id))
        assert beats[0].id == beat3.id
        assert beats[0].position == 1
        # Other beats should shift
        assert beats[1].id == beat1.id
        assert beats[1].position == 2
        assert beats[2].id == beat2.id
        assert beats[2].position == 3

    async def test_link_candidate_to_beat(self, repo, sample_story, sample_candidate):
        """Test linking a candidate to a beat."""
        beat = await repo.create_beat(
            story_id=str(sample_story.id),
            position=1,
            beat_type="scene",
            title="Beat with Candidate",
        )
        
        # Initially no candidate
        assert beat.candidate_id is None
        
        updated = await repo.link_candidate_to_beat(str(beat.id), str(sample_candidate.id))
        
        assert updated is not None
        assert updated.candidate_id == str(sample_candidate.id)

    async def test_link_candidate_to_beat_replace(self, repo, sample_story, sample_candidate, db_session):
        """Test replacing a candidate on a beat."""
        from app.db.models import SourceRecord
        
        # Create second source record
        source2 = SourceRecord(
            id=str(uuid4()),
            workspace_id="test-workspace",
            source_type="upload",
            title="Test Video 2",
            status="completed",
            original_metadata={},
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db_session.add(source2)
        await db_session.commit()
        await db_session.refresh(source2)
        
        candidate2 = MediaAsset(
            id=str(uuid4()),
            workspace_id="test-workspace",
            source_id=source2.id,
            storage_key="s3://test-bucket/video2.mp4",
            checksum="def456",
            container="mp4",
            video_codec="h264",
            duration_ms=120000,
            width=1920,
            height=1080,
            asset_role="original",
            validation_status="completed",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db_session.add(candidate2)
        await db_session.commit()
        
        beat = await repo.create_beat(
            story_id=str(sample_story.id),
            position=1,
            beat_type="scene",
            title="Beat with Candidate",
            candidate_id=str(sample_candidate.id),
        )
        
        # Replace with new candidate
        updated = await repo.link_candidate_to_beat(str(beat.id), str(candidate2.id))
        
        assert updated.candidate_id == str(candidate2.id)

    async def test_unlink_candidate_from_beat(self, repo, sample_story, sample_candidate):
        """Test unlinking a candidate from a beat."""
        beat = await repo.create_beat(
            story_id=str(sample_story.id),
            position=1,
            beat_type="scene",
            title="Beat with Candidate",
            candidate_id=str(sample_candidate.id),
        )
        
        assert beat.candidate_id == str(sample_candidate.id)
        
        updated = await repo.unlink_candidate_from_beat(str(beat.id))
        
        assert updated is not None
        assert updated.candidate_id is None

    async def test_unlink_candidate_from_beat_not_linked(self, repo, sample_story):
        """Test unlinking candidate from beat that has none."""
        beat = await repo.create_beat(
            story_id=str(sample_story.id),
            position=1,
            beat_type="scene",
            title="Beat without Candidate",
        )
        
        updated = await repo.unlink_candidate_from_beat(str(beat.id))
        
        assert updated is not None
        assert updated.candidate_id is None

    async def test_beat_unique_constraint(self, repo, sample_story):
        """Test that duplicate positions raise an error."""
        await repo.create_beat(story_id=str(sample_story.id), position=1, beat_type="scene", title="Beat 1")
        
        # Creating another beat at position 1 should fail at DB level
        with pytest.raises(Exception):  # IntegrityError or similar
            await repo.create_beat(story_id=str(sample_story.id), position=1, beat_type="scene", title="Beat 1 Duplicate")