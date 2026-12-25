"""Unit tests for DraftRepository (CLIP-STUDIO-001)."""

import pytest
from uuid import uuid4
from datetime import datetime, UTC

from app.db.models import Draft, DraftVersion, TimelineTrack, TimelineClip
from app.repositories.draft_repository import DraftRepository


@pytest.fixture
async def repo(db_session):
    """Create a DraftRepository instance."""
    return DraftRepository(db_session)


@pytest.fixture
async def sample_draft(db_session):
    """Create a sample draft."""
    draft = Draft(
        id=str(uuid4()),
        workspace_id="test-workspace",
        story_id=None,
        source_video_id="test-source-video",
        candidate_id=None,
        title="Test Draft",
        description="A test draft",
        status="editing",
        timeline={"tracks": []},
        source_map=None,
        metadata={"created_by": "test-user"},
        version=1,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db_session.add(draft)
    await db_session.commit()
    await db_session.refresh(draft)
    return draft


class TestDraftRepository:
    """Tests for DraftRepository CRUD operations."""

    async def test_create_draft(self, repo):
        """Test creating a draft with initial version."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="test-source-video",
            title="New Draft",
            description="A new draft",
            created_by="test-user",
        )
        
        assert draft.id is not None
        assert draft.title == "New Draft"
        assert draft.workspace_id == "test-workspace"
        assert draft.source_video_id == "test-source-video"
        assert draft.version == 1
        assert draft.status == "editing"
        assert draft.metadata.get("created_by") == "test-user"
        
        # Verify initial version was created
        versions = await repo.get_draft_versions(draft.id)
        assert len(versions) == 1
        assert versions[0].version == 1
        assert versions[0].title == "New Draft"

    async def test_create_draft_with_story_and_candidate(self, repo):
        """Test creating a draft linked to story and candidate."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            story_id="test-story",
            source_video_id="test-source-video",
            candidate_id="test-candidate",
            title="Draft with Story",
            created_by="test-user",
        )
        
        assert draft.story_id == "test-story"
        assert draft.candidate_id == "test-candidate"

    async def test_get_draft_by_id(self, repo, sample_draft):
        """Test getting a draft by ID."""
        draft = await repo.get_draft_by_id(sample_draft.id)
        
        assert draft is not None
        assert draft.id == sample_draft.id
        assert draft.title == sample_draft.title

    async def test_get_draft_by_id_with_version(self, repo, sample_draft):
        """Test getting a draft with version information."""
        draft = await repo.get_draft_by_id_with_version(sample_draft.id, expected_version=1)
        
        assert draft is not None
        assert draft.id == sample_draft.id
        assert draft.version == 1

    async def test_get_draft_by_id_not_found(self, repo):
        """Test getting a non-existent draft."""
        draft = await repo.get_draft_by_id(str(uuid4()))
        assert draft is None

    async def test_list_drafts(self, repo, sample_draft):
        """Test listing drafts with pagination."""
        drafts = await repo.list_drafts(
            workspace_id="test-workspace",
            skip=0,
            limit=10,
        )
        
        assert len(drafts) >= 1
        assert any(d.id == sample_draft.id for d in drafts)

    async def test_list_drafts_with_filters(self, repo, sample_draft):
        """Test listing drafts with various filters."""
        # Filter by source video
        drafts = await repo.list_drafts(
            workspace_id="test-workspace",
            source_video_id="test-source-video",
            skip=0,
            limit=10,
        )
        assert len(drafts) >= 1
        
        # Filter by status
        drafts = await repo.list_drafts(
            workspace_id="test-workspace",
            status="editing",
            skip=0,
            limit=10,
        )
        assert len(drafts) >= 1
        assert all(d.status == "editing" for d in drafts)

    async def test_count_drafts(self, repo, sample_draft):
        """Test counting drafts."""
        count = await repo.count_drafts(workspace_id="test-workspace")
        assert count >= 1
        
        count_filtered = await repo.count_drafts(
            workspace_id="test-workspace",
            status="editing",
        )
        assert count_filtered >= 1

    async def test_update_draft(self, repo, sample_draft):
        """Test updating a draft with optimistic locking."""
        original_version = sample_draft.version
        updated = await repo.update_draft(
            draft_id=sample_draft.id,
            expected_version=sample_draft.version,
            title="Updated Title",
            description="Updated description",
        )
        
        assert updated is not None
        assert updated.title == "Updated Title"
        assert updated.description == "Updated description"
        assert updated.version == original_version + 1

    async def test_update_draft_optimistic_lock_conflict(self, repo, sample_draft):
        """Test optimistic locking conflict on update."""
        # Try to update with stale version
        updated = await repo.update_draft(
            draft_id=sample_draft.id,
            expected_version=sample_draft.version + 1,  # Wrong version
            title="Should Fail",
        )
        
        assert updated is None

    async def test_update_draft_not_found(self, repo):
        """Test updating a non-existent draft."""
        updated = await repo.update_draft(
            draft_id=str(uuid4()),
            expected_version=1,
            title="Won't work",
        )
        assert updated is None

    async def test_delete_draft(self, repo, sample_draft):
        """Test deleting a draft."""
        result = await repo.delete_draft(sample_draft.id)
        assert result is True
        
        # Verify it's gone
        draft = await repo.get_draft_by_id(sample_draft.id)
        assert draft is None

    async def test_delete_draft_not_found(self, repo):
        """Test deleting a non-existent draft."""
        result = await repo.delete_draft(str(uuid4()))
        assert result is False


class TestDraftVersionRepository:
    """Tests for DraftVersion operations."""

    async def test_create_version(self, repo, sample_draft):
        """Test creating a version snapshot."""
        version = await repo.create_version(
            draft_id=sample_draft.id,
            version=sample_draft.version,
            title=sample_draft.title,
            description=sample_draft.description,
            timeline=sample_draft.timeline,
            source_map=sample_draft.source_map,
            metadata=sample_draft.metadata,
            created_by="test-user",
            change_summary="Initial version",
        )
        
        assert version.id is not None
        assert version.draft_id == sample_draft.id
        assert version.version == sample_draft.version
        assert version.title == sample_draft.title
        assert version.change_summary == "Initial version"

    async def test_get_draft_versions(self, repo, sample_draft):
        """Test listing versions for a draft."""
        # Create initial version (the fixture creates draft directly, bypassing repo.create_draft)
        await repo.create_version(
            draft_id=sample_draft.id,
            version=1,
            title=sample_draft.title,
            description=sample_draft.description,
            timeline=sample_draft.timeline,
            source_map=sample_draft.source_map,
            metadata=sample_draft.metadata,
            created_by="test-user",
            change_summary="Initial version",
        )
        # Create a few more versions
        await repo.create_version(
            draft_id=sample_draft.id,
            version=2,
            title="Version 2",
            description="Updated",
            timeline={"tracks": []},
            metadata={},
            created_by="test-user",
        )
        await repo.create_version(
            draft_id=sample_draft.id,
            version=3,
            title="Version 3",
            description="Another update",
            timeline={"tracks": []},
            metadata={},
            created_by="test-user",
        )
        
        versions = await repo.get_draft_versions(draft_id=sample_draft.id)
        
        assert len(versions) == 3  # Initial + 2 new
        # Should be ordered by version desc
        assert versions[0].version == 3
        assert versions[1].version == 2
        assert versions[2].version == 1

    async def test_get_latest_version(self, repo, sample_draft):
        """Test getting the latest version."""
        await repo.create_version(
            draft_id=sample_draft.id,
            version=2,
            title="Version 2",
            description="Updated",
            timeline={"tracks": []},
            metadata={},
            created_by="test-user",
        )
        
        latest = await repo.get_latest_version(sample_draft.id)
        
        assert latest is not None
        assert latest.version == 2

    async def test_get_version_by_number(self, repo, sample_draft):
        """Test getting a specific version by number."""
        # Create initial version
        await repo.create_version(
            draft_id=sample_draft.id,
            version=1,
            title=sample_draft.title,
            description=sample_draft.description,
            timeline=sample_draft.timeline,
            source_map=sample_draft.source_map,
            metadata=sample_draft.metadata,
            created_by="test-user",
            change_summary="Initial version",
        )
        
        version = await repo.get_version_by_number(sample_draft.id, 1)
        
        assert version is not None
        assert version.version == 1
        
        # Non-existent version
        version = await repo.get_version_by_number(sample_draft.id, 999)
        assert version is None

    async def test_count_draft_versions(self, repo, sample_draft):
        """Test counting versions."""
        # Create initial version
        await repo.create_version(
            draft_id=sample_draft.id,
            version=1,
            title=sample_draft.title,
            description=sample_draft.description,
            timeline=sample_draft.timeline,
            source_map=sample_draft.source_map,
            metadata=sample_draft.metadata,
            created_by="test-user",
            change_summary="Initial version",
        )
        
        count = await repo.count_draft_versions(sample_draft.id)
        assert count == 1
        
        await repo.create_version(
            draft_id=sample_draft.id,
            version=2,
            title="V2",
            description="",
            timeline={},
            metadata={},
            created_by="test-user",
        )
        
        count = await repo.count_draft_versions(sample_draft.id)
        assert count == 2


class TestTimelineTrackRepository:
    """Tests for TimelineTrack operations."""

    async def test_create_track(self, repo, sample_draft):
        """Test creating a timeline track."""
        track = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
            name="Video Track 1",
        )
        
        assert track.id is not None
        assert track.draft_id == sample_draft.id
        assert track.track_index == 0
        assert track.track_type == "video"
        assert track.name == "Video Track 1"
        assert track.is_enabled is True
        assert track.is_locked is False
        assert track.volume == 1.0

    async def test_create_multiple_tracks(self, repo, sample_draft):
        """Test creating multiple tracks with different types."""
        track_types = ["video", "audio", "captions", "broll", "effects"]
        
        for i, track_type in enumerate(track_types):
            track = await repo.create_track(
                draft_id=sample_draft.id,
                track_index=i,
                track_type=track_type,
                name=f"{track_type.capitalize()} Track",
            )
            assert track.track_type == track_type
            assert track.track_index == i

    async def test_list_tracks_for_draft(self, repo, sample_draft):
        """Test listing tracks for a draft."""
        await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
        )
        await repo.create_track(
            draft_id=sample_draft.id,
            track_index=1,
            track_type="audio",
        )
        
        tracks = await repo.list_tracks_for_draft(sample_draft.id)
        
        assert len(tracks) == 2
        assert tracks[0].track_index == 0
        assert tracks[1].track_index == 1

    async def test_reorder_tracks(self, repo, sample_draft):
        """Test reordering tracks."""
        track1 = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
        )
        track2 = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=1,
            track_type="audio",
        )
        track3 = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=2,
            track_type="captions",
        )
        
        # Reorder: move track3 to position 0, track1 to position 2
        new_order = [
            (track3.id, 0),
            (track2.id, 1),
            (track1.id, 2),
        ]
        
        await repo.reorder_tracks(sample_draft.id, new_order)
        
        tracks = await repo.list_tracks_for_draft(sample_draft.id)
        assert tracks[0].id == track3.id
        assert tracks[1].id == track2.id
        assert tracks[2].id == track1.id

    async def test_reorder_tracks_partial(self, repo, sample_draft):
        """Test partial reorder (only some tracks moved)."""
        track1 = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
        )
        track2 = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=1,
            track_type="audio",
        )
        
        # Only update track2's index
        await repo.reorder_tracks(sample_draft.id, [(track2.id, 0)])
        
        tracks = await repo.list_tracks_for_draft(sample_draft.id)
        assert tracks[0].id == track2.id
        assert tracks[1].id == track1.id

    async def test_delete_tracks_for_draft(self, repo, sample_draft):
        """Test deleting all tracks for a draft."""
        await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
        )
        await repo.create_track(
            draft_id=sample_draft.id,
            track_index=1,
            track_type="audio",
        )
        
        await repo.delete_tracks_for_draft(sample_draft.id)
        
        tracks = await repo.list_tracks_for_draft(sample_draft.id)
        assert len(tracks) == 0


class TestTimelineClipRepository:
    """Tests for TimelineClip operations."""

    async def test_create_clip(self, repo, sample_draft):
        """Test creating a timeline clip."""
        track = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
        )
        
        clip = await repo.create_clip(
            track_id=track.id,
            clip_type="video",
            source_ref_id="source-123",
            source_ref_type="source_record",
            start_time=0,
            end_time=5000,
            source_start=0,
            source_end=5000,
        )
        
        assert clip.id is not None
        assert clip.track_id == track.id
        assert clip.clip_type == "video"
        assert clip.source_ref_id == "source-123"
        assert clip.source_ref_type == "source_record"
        assert clip.start_time == 0
        assert clip.end_time == 5000
        assert clip.source_start == 0
        assert clip.source_end == 5000

    async def test_create_clips_of_different_types(self, repo, sample_draft):
        """Test creating clips of all valid types."""
        clip_types = ["video", "audio", "caption", "broll", "effect"]
        # Map clip_type to track_type (track types are plural: captions, effects)
        track_type_map = {
            "video": "video",
            "audio": "audio",
            "caption": "captions",
            "broll": "broll",
            "effect": "effects",
        }
        
        for i, clip_type in enumerate(clip_types):
            track = await repo.create_track(
                draft_id=sample_draft.id,
                track_index=i,
                track_type=track_type_map[clip_type],
            )
            
            clip = await repo.create_clip(
                track_id=track.id,
                clip_type=clip_type,
                start_time=i * 1000,
                end_time=(i + 1) * 1000,
            )
            assert clip.clip_type == clip_type

    async def test_get_clips_for_track(self, repo, sample_draft):
        """Test getting clips for a track."""
        track = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
        )
        
        await repo.create_clip(
            track_id=track.id,
            clip_type="video",
            start_time=0,
            end_time=1000,
        )
        await repo.create_clip(
            track_id=track.id,
            clip_type="video",
            start_time=1000,
            end_time=2000,
        )
        
        clips = await repo.list_clips_for_track(track.id)
        
        assert len(clips) == 2
        assert clips[0].start_time == 0
        assert clips[1].start_time == 1000

    async def test_move_clip(self, repo, sample_draft):
        """Test moving a clip to a different track/time."""
        track1 = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
        )
        track2 = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=1,
            track_type="video",
        )
        
        clip = await repo.create_clip(
            track_id=track1.id,
            clip_type="video",
            start_time=0,
            end_time=1000,
        )
        
        # Move to track2 at different time
        moved = await repo.move_clip(
            clip_id=clip.id,
            new_track_id=track2.id,
            new_start_time=2000,
        )
        
        assert moved is not None
        assert moved.track_id == track2.id
        assert moved.start_time == 2000
        assert moved.end_time == 3000  # Duration preserved (1000ms)
        assert moved.end_time == 3000

    async def test_delete_clip(self, repo, sample_draft):
        """Test deleting a clip."""
        track = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
        )
        
        clip = await repo.create_clip(
            track_id=track.id,
            clip_type="video",
            start_time=0,
            end_time=1000,
        )
        
        result = await repo.delete_clip(clip.id)
        assert result is True
        
        clips = await repo.list_clips_for_track(track.id)
        assert len(clips) == 0

    async def test_delete_clip_not_found(self, repo):
        """Test deleting a non-existent clip."""
        result = await repo.delete_clip(str(uuid4()))
        assert result is False


class TestDraftWorkspaceScoping:
    """Tests for workspace-scoped queries."""

    async def test_list_drafts_workspace_isolation(self, repo, db_session):
        """Test that drafts are isolated by workspace."""
        # Create drafts in different workspaces
        await repo.create_draft(
            workspace_id="workspace-a",
            source_video_id="video-1",
            title="Draft A",
            created_by="user-1",
        )
        await repo.create_draft(
            workspace_id="workspace-b",
            source_video_id="video-2",
            title="Draft B",
            created_by="user-2",
        )
        
        drafts_a = await repo.list_drafts(workspace_id="workspace-a", skip=0, limit=10)
        drafts_b = await repo.list_drafts(workspace_id="workspace-b", skip=0, limit=10)
        
        assert len(drafts_a) == 1
        assert drafts_a[0].title == "Draft A"
        assert len(drafts_b) == 1
        assert drafts_b[0].title == "Draft B"

    async def test_create_draft_workspace_scoped_version(self, repo):
        """Test that versions are scoped to draft's workspace."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test",
            created_by="user-1",
        )
        
        versions = await repo.get_draft_versions(draft.id)
        assert len(versions) == 1
        assert versions[0].draft_id == draft.id


class TestClipTrimAndResize:
    """Tests for CLIP-003: clip trim and resize operations."""

    async def test_trim_clip_start_time(self, repo, db_session):
        """Test trimming clip start time."""
        # Create draft, track, and clip
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        original_version = draft.version
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=10000,
            end_time=20000,
        )

        # Trim clip start from 10000 to 12000
        updated_clip = await repo.trim_clip(
            clip_id=str(clip.id),
            expected_version=draft.version,
            new_start_time=12000,
        )

        assert updated_clip is not None
        assert updated_clip.start_time == 12000
        assert updated_clip.end_time == 20000

        # Verify draft version incremented by 1
        updated_draft = await repo.get_draft_by_id(draft.id)
        assert updated_draft.version == original_version + 1

    async def test_trim_clip_end_time(self, repo, db_session):
        """Test trimming clip end time."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        original_version = draft.version
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=10000,
            end_time=20000,
        )

        # Trim clip end from 20000 to 18000
        updated_clip = await repo.trim_clip(
            clip_id=str(clip.id),
            expected_version=draft.version,
            new_end_time=18000,
        )

        assert updated_clip is not None
        assert updated_clip.start_time == 10000
        assert updated_clip.end_time == 18000

        # Verify draft version incremented by 1
        updated_draft = await repo.get_draft_by_id(draft.id)
        assert updated_draft.version == original_version + 1

    async def test_trim_clip_both_times(self, repo, db_session):
        """Test trimming both start and end time."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        original_version = draft.version
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=10000,
            end_time=20000,
        )

        # Trim both start and end
        updated_clip = await repo.trim_clip(
            clip_id=str(clip.id),
            expected_version=draft.version,
            new_start_time=12000,
            new_end_time=18000,
        )

        assert updated_clip is not None
        assert updated_clip.start_time == 12000
        assert updated_clip.end_time == 18000

        # Verify draft version incremented by 1
        updated_draft = await repo.get_draft_by_id(draft.id)
        assert updated_draft.version == original_version + 1

    async def test_trim_clip_minimum_duration(self, repo, db_session):
        """Test that minimum clip duration (1000ms) is enforced."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=10000,
            end_time=20000,
        )

        # Try to trim to less than 1000ms duration - should fail
        updated_clip = await repo.trim_clip(
            clip_id=str(clip.id),
            expected_version=draft.version,
            new_start_time=19500,  # Only 500ms duration
        )

        assert updated_clip is None  # Should fail

    async def test_trim_clip_optimistic_lock_conflict(self, repo, db_session):
        """Test optimistic locking conflict on trim."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=10000,
            end_time=20000,
        )
        original_version = draft.version
        # Update draft externally (simulate another user)
        updated_draft = await repo.update_draft(
            draft_id=str(draft.id),
            expected_version=draft.version,
            title="Updated by another user",
        )
        assert updated_draft is not None
        assert updated_draft.version == original_version + 1
        
        # Try to trim with stale version - should fail
        updated_clip = await repo.trim_clip(
            clip_id=str(clip.id),
                    expected_version=original_version,  # stale version
            new_start_time=12000,
        )
        
        assert updated_clip is None  # Conflict

    async def test_trim_clip_not_found(self, repo):
        """Test trimming non-existent clip."""
        result = await repo.trim_clip(
            clip_id="non-existent-id",
            expected_version=1,
            new_start_time=1000,
        )
        assert result is None

    async def test_resize_clip(self, repo, db_session):
        """Test resizing clip by changing duration."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        original_version = draft.version
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=10000,
            end_time=20000,  # 10000ms duration
        )

        # Resize to 5000ms (end_time = start_time + 5000)
        updated_clip = await repo.resize_clip(
            clip_id=str(clip.id),
            expected_version=draft.version,
            new_duration=5000,
        )

        assert updated_clip is not None
        assert updated_clip.start_time == 10000
        assert updated_clip.end_time == 15000  # 10000 + 5000

        # Verify draft version incremented by 1
        updated_draft = await repo.get_draft_by_id(draft.id)
        assert updated_draft.version == original_version + 1

    async def test_resize_clip_minimum_duration(self, repo, db_session):
        """Test that resize enforces minimum duration."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=10000,
            end_time=20000,
        )
        
        # Try to resize to less than minimum - should fail
        updated_clip = await repo.resize_clip(
            clip_id=str(clip.id),
            expected_version=draft.version,
            new_duration=500,  # Less than 1000ms minimum
        )
        
        assert updated_clip is None


class TestGetAdjacentClips:
    """Tests for CLIP-003: get adjacent clips for snap logic."""

    async def test_get_adjacent_clips_both_sides(self, repo, db_session):
        """Test getting clips before and after a position."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        # Create clips at positions 0-5000, 5000-10000, 10000-15000
        clip1 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=0,
            end_time=5000,
        )
        clip2 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=5000,
            end_time=10000,
        )
        clip3 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
                    start_time=6000,
                    end_time=11000,
        )
        
        # Query position near clip1's end (within default 1000ms threshold)
        # clip_before: greatest end_time <= 5500 -> clip1 (ends at 5000, diff=500ms <= threshold)
        # clip_after: smallest start_time >= 5500 -> clip3 (starts at 6000, diff=500ms <= threshold)
        clip_before, clip_after = await repo.get_adjacent_clips(track_id=str(track.id), position=5500)
        
        assert clip_before is not None
        assert clip_before.id == clip1.id  # clip1 ends at 5000 <= 5500, diff=500ms <= 1000ms threshold
        assert clip_after is not None
        assert clip_after.id == clip3.id  # clip3 starts at 6000 >= 5500, diff=500ms <= 1000ms threshold

    async def test_get_adjacent_clips_at_boundary(self, repo, db_session):
        """Test getting adjacent clips at clip boundary."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip1 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=0,
            end_time=5000,
        )
        clip2 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=5000,
            end_time=10000,
        )
        
        # Query exactly at boundary (5000)
        clip_before, clip_after = await repo.get_adjacent_clips(track_id=str(track.id), position=5000)
        
        assert clip_before is not None
        assert clip_before.id == clip1.id
        assert clip_after is not None
        assert clip_after.id == clip2.id

    async def test_get_adjacent_clips_before_first(self, repo, db_session):
        """Test getting adjacent clips before first clip."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip1 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=5000,
            end_time=10000,
        )
        
        # Query before first clip (within 1000ms threshold)
        clip_before, clip_after = await repo.get_adjacent_clips(track_id=str(track.id), position=4500)
        
        assert clip_before is None
        assert clip_after is not None
        assert clip_after.id == clip1.id

    async def test_get_adjacent_clips_after_last(self, repo, db_session):
        """Test getting adjacent clips after last clip."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip1 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=0,
            end_time=5000,
        )
        
        # Query after last clip (within 1000ms threshold)
        clip_before, clip_after = await repo.get_adjacent_clips(track_id=str(track.id), position=5500)
        
        assert clip_before is not None
        assert clip_before.id == clip1.id
        assert clip_after is None

    async def test_get_adjacent_clips_empty_track(self, repo, db_session):
        """Test getting adjacent clips on empty track."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        
        clip_before, clip_after = await repo.get_adjacent_clips(track_id=str(track.id), position=5000)
        
        assert clip_before is None
        assert clip_after is None


class TestSnapClip:
    """Tests for CLIP-003: snap clip to nearest boundary."""

    async def test_snap_clip_to_previous_clip_end(self, repo, db_session):
        """Test snapping clip to end of previous clip."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip1 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=0,
            end_time=5000,
        )
        clip2 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=7000,  # Gap of 2000ms
            end_time=12000,
        )
        
        # Snap clip2 to clip1's end (5000) - within 1000ms threshold
        snapped = await repo.snap_clip(
            clip_id=str(clip2.id),
            target_position=5000,
            snap_threshold=1000,
            expected_version=draft.version,
        )
        
        assert snapped is not None
        # clip2 duration is 5000ms, so it should move to start at 5000, end at 10000
        assert snapped.start_time == 5000
        assert snapped.end_time == 10000

    async def test_snap_clip_to_next_clip_start(self, repo, db_session):
        """Test snapping clip start to start of next clip."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip1 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=0,
            end_time=5000,
        )
        clip2 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=7000,
            end_time=12000,
        )
        
        # Snap clip1 to clip2's start (7000) - within 1000ms threshold
        # Implementation snaps clip's START to the boundary
        snapped = await repo.snap_clip(
            clip_id=str(clip1.id),
            target_position=7000,
            snap_threshold=1000,
            expected_version=draft.version,
        )
        
        assert snapped is not None
        # clip1 duration is 5000ms, snapped to start at 7000, end at 12000
        assert snapped.start_time == 7000
        assert snapped.end_time == 12000

    async def test_snap_clip_no_snap_outside_threshold(self, repo, db_session):
        """Test that clip moves to target_position when no snap occurs (outside threshold)."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip1 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=0,
            end_time=5000,
        )
        clip2 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=7000,
            end_time=12000,
        )
        
        # Snap with threshold smaller than gap (2000ms gap, 500ms threshold)
        # Use target_position=6000 which is 1000ms from clip1 end (5000)
        # clip_after is excluded (clip2), so no snap occurs
        snapped = await repo.snap_clip(
            clip_id=str(clip2.id),
            target_position=6000,
            snap_threshold=500,
            expected_version=draft.version,
        )
        
        assert snapped is not None
        # No snap occurs, so clip moves to target_position (6000) with same duration (5000ms)
        assert snapped.start_time == 6000
        assert snapped.end_time == 11000

    async def test_snap_clip_optimistic_lock_conflict(self, repo, db_session):
        """Test optimistic locking conflict on snap."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        clip1 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=0,
            end_time=5000,
        )
        clip2 = await repo.create_clip(
            track_id=str(track.id),
            clip_type="video",
            start_time=7000,
            end_time=12000,
        )
        
        # Refresh draft to get current version after track/clip creation
        draft = await repo.get_draft_by_id(draft.id)
        
        # Update draft externally - this increments version
        await repo.update_draft(
            draft_id=str(draft.id),
            expected_version=draft.version,
            title="Updated by another user",
        )
        
        # Try to snap with stale version (old draft.version)
        old_version = draft.version - 1  # stale version
        snapped = await repo.snap_clip(
            clip_id=str(clip2.id),
            target_position=5000,
            snap_threshold=1000,
            expected_version=old_version,
        )
        
        assert snapped is None  # Conflict


class TestUpdateTrackSettings:
    """Tests for CLIP-003: update track settings (lock, mute, solo, volume)."""

    async def test_update_track_settings_lock(self, repo, db_session):
        """Test updating track lock setting."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
            is_locked=False,
        )
        
        updated_track = await repo.update_track_settings(
            track_id=str(track.id),
            expected_version=draft.version,
            is_locked=True,
        )
        
        assert updated_track is not None
        assert updated_track.is_locked is True

    async def test_update_track_settings_mute(self, repo, db_session):
        """Test updating track mute setting."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="audio",
            is_muted=False,
        )
        
        updated_track = await repo.update_track_settings(
            track_id=str(track.id),
            expected_version=draft.version,
            is_muted=True,
        )
        
        assert updated_track is not None
        assert updated_track.is_muted is True

    async def test_update_track_settings_solo(self, repo, db_session):
        """Test updating track solo setting."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="audio",
            is_solo=False,
        )
        
        updated_track = await repo.update_track_settings(
            track_id=str(track.id),
            expected_version=draft.version,
            is_solo=True,
        )
        
        assert updated_track is not None
        assert updated_track.is_solo is True

    async def test_update_track_settings_volume(self, repo, db_session):
        """Test updating track volume."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="audio",
            volume=1.0,
        )
        
        updated_track = await repo.update_track_settings(
            track_id=str(track.id),
            expected_version=draft.version,
            volume=1.5,
        )
        
        assert updated_track is not None
        assert updated_track.volume == 1.5

    async def test_update_track_settings_multiple(self, repo, db_session):
        """Test updating multiple track settings at once."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="audio",
            is_locked=False,
            is_muted=False,
            is_solo=False,
            volume=1.0,
        )
        
        updated_track = await repo.update_track_settings(
            track_id=str(track.id),
            expected_version=draft.version,
            is_locked=True,
            is_muted=True,
            volume=0.5,
        )
        
        assert updated_track is not None
        assert updated_track.is_locked is True
        assert updated_track.is_muted is True
        assert updated_track.is_solo is False
        assert updated_track.volume == 0.5

    async def test_update_track_settings_optimistic_lock_conflict(self, repo, db_session):
        """Test optimistic locking conflict on track settings update."""
        draft = await repo.create_draft(
            workspace_id="test-workspace",
            source_video_id="video-1",
            title="Test Draft",
            created_by="user-1",
        )
        track = await repo.create_track(
            draft_id=str(draft.id),
            track_index=0,
            track_type="video",
        )
        
        # Refresh draft to get current version after track creation
        draft = await repo.get_draft_by_id(draft.id)
        
        # Update draft externally - this increments version
        await repo.update_draft(
            draft_id=str(draft.id),
            expected_version=draft.version,
            title="Updated by another user",
        )
        
        # Try to update track with stale version (old draft.version)
        old_version = draft.version - 1  # stale version
        updated_track = await repo.update_track_settings(
            track_id=str(track.id),
            expected_version=old_version,
            is_locked=True,
        )
        
        assert updated_track is None  # Conflict

    async def test_update_track_settings_not_found(self, repo):
        """Test updating settings for non-existent track."""
        result = await repo.update_track_settings(
            track_id="non-existent-id",
            expected_version=1,
            is_locked=True,
        )
        assert result is None