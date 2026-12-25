"""Unit tests for TimelineRepository (CLIP-STUDIO-001)."""

import pytest
from uuid import uuid4
from datetime import datetime, UTC

from app.db.models import Draft, TimelineTrack, TimelineClip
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


class TestTimelineTrackCRUD:
    """Tests for TimelineTrack CRUD operations."""

    async def test_create_track(self, repo, sample_draft):
        """Test creating a timeline track."""
        track = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
            name="Main Video",
            is_enabled=True,
            is_locked=False,
            volume=1.0,
            metadata={"color": "#FF0000"},
        )
        
        assert track.id is not None
        assert track.draft_id == sample_draft.id
        assert track.track_index == 0
        assert track.track_type == "video"
        assert track.name == "Main Video"
        assert track.is_enabled is True
        assert track.is_locked is False
        assert track.volume == 1.0
        assert track.metadata == {"color": "#FF0000"}

    async def test_create_tracks_all_types(self, repo, sample_draft):
        """Test creating tracks of all valid types."""
        track_types = ["video", "audio", "captions", "broll", "effects"]
        
        for i, track_type in enumerate(track_types):
            track = await repo.create_track(
                draft_id=sample_draft.id,
                track_index=i,
                track_type=track_type,
                name=f"{track_type} Track",
            )
            assert track.track_type == track_type
            assert track.track_index == i

    async def test_create_track_invalid_type(self, repo, sample_draft):
        """Test that invalid track type raises error (check constraint)."""
        with pytest.raises(Exception):
            await repo.create_track(
                draft_id=sample_draft.id,
                track_index=0,
                track_type="invalid_type",
            )

    async def test_list_tracks_for_draft(self, repo, sample_draft):
        """Test listing tracks for a draft in order."""
        await repo.create_track(draft_id=sample_draft.id, track_index=2, track_type="effects")
        await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        await repo.create_track(draft_id=sample_draft.id, track_index=1, track_type="audio")
        
        tracks = await repo.list_tracks_for_draft(sample_draft.id)
        
        assert len(tracks) == 3
        assert tracks[0].track_index == 0
        assert tracks[0].track_type == "video"
        assert tracks[1].track_index == 1
        assert tracks[1].track_type == "audio"
        assert tracks[2].track_index == 2
        assert tracks[2].track_type == "effects"

    async def test_reorder_tracks(self, repo, sample_draft):
        """Test reordering tracks by updating track_index."""
        track1 = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        track2 = await repo.create_track(draft_id=sample_draft.id, track_index=1, track_type="audio")
        track3 = await repo.create_track(draft_id=sample_draft.id, track_index=2, track_type="captions")
        
        # Reorder: track3 -> 0, track2 -> 1, track1 -> 2
        new_order = [
            (track3.id, 0),
            (track2.id, 1),
            (track1.id, 2),
        ]
        
        await repo.reorder_tracks(sample_draft.id, new_order)
        
        tracks = await repo.list_tracks_for_draft(sample_draft.id)
        assert tracks[0].id == track3.id
        assert tracks[0].track_index == 0
        assert tracks[1].id == track2.id
        assert tracks[1].track_index == 1
        assert tracks[2].id == track1.id
        assert tracks[2].track_index == 2

    async def test_reorder_tracks_partial(self, repo, sample_draft):
        """Test partial reorder (only some tracks)."""
        track1 = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        track2 = await repo.create_track(draft_id=sample_draft.id, track_index=1, track_type="audio")
        track3 = await repo.create_track(draft_id=sample_draft.id, track_index=2, track_type="broll")
        
        # Only move track2 to position 0
        await repo.reorder_tracks(sample_draft.id, [(track2.id, 0)])
        
        tracks = await repo.list_tracks_for_draft(sample_draft.id)
        assert tracks[0].id == track2.id
        assert tracks[0].track_index == 0
        assert tracks[1].id == track1.id
        assert tracks[1].track_index == 1
        assert tracks[2].id == track3.id
        assert tracks[2].track_index == 2

    async def test_delete_tracks_for_draft(self, repo, sample_draft):
        """Test deleting all tracks for a draft (cascades to clips)."""
        track1 = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        track2 = await repo.create_track(draft_id=sample_draft.id, track_index=1, track_type="audio")
        
        # Add clips to tracks
        await repo.create_clip(track_id=track1.id, clip_type="video", start_time=0, end_time=1000)
        await repo.create_clip(track_id=track2.id, clip_type="audio", start_time=0, end_time=1000)
        
        await repo.delete_tracks_for_draft(sample_draft.id)
        
        tracks = await repo.list_tracks_for_draft(sample_draft.id)
        assert len(tracks) == 0
        
        # Clips should also be deleted (cascade)
        clips1 = await repo.list_clips_for_track(track1.id)
        clips2 = await repo.list_clips_for_track(track2.id)
        assert len(clips1) == 0
        assert len(clips2) == 0


class TestTimelineClipCRUD:
    """Tests for TimelineClip CRUD operations."""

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
            source_ref_id="source-record-123",
            source_ref_type="source_record",
            start_time=0,
            end_time=5000,
            source_start=1000,
            source_end=6000,
            properties={"opacity": 1.0, "scale": 1.0},
            metadata={"original_filename": "video.mp4"},
        )
        
        assert clip.id is not None
        assert clip.track_id == track.id
        assert clip.clip_type == "video"
        assert clip.source_ref_id == "source-record-123"
        assert clip.source_ref_type == "source_record"
        assert clip.start_time == 0
        assert clip.end_time == 5000
        assert clip.source_start == 1000
        assert clip.source_end == 6000
        assert clip.properties == {"opacity": 1.0, "scale": 1.0}
        assert clip.metadata == {"original_filename": "video.mp4"}

    async def test_create_clips_all_types(self, repo, sample_draft):
        """Test creating clips of all valid types."""
        clip_type_to_track_type = {
            "video": "video",
            "audio": "audio", 
            "caption": "captions",
            "broll": "broll",
            "effect": "effects",
        }
        
        for i, (clip_type, track_type) in enumerate(clip_type_to_track_type.items()):
            track = await repo.create_track(
                draft_id=sample_draft.id,
                track_index=i,
                track_type=track_type,
            )
            
            clip = await repo.create_clip(
                track_id=track.id,
                clip_type=clip_type,
                start_time=i * 1000,
                end_time=(i + 1) * 1000,
            )
            assert clip.clip_type == clip_type

    async def test_create_clip_invalid_type(self, repo, sample_draft):
        """Test that invalid clip type raises error (check constraint)."""
        track = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
        )
        
        with pytest.raises(Exception):
            await repo.create_clip(
                track_id=track.id,
                clip_type="invalid_type",
                start_time=0,
                end_time=1000,
            )

    async def test_create_clip_invalid_duration(self, repo, sample_draft):
        """Test that end_time <= start_time raises error (check constraint)."""
        track = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
        )
        
        with pytest.raises(Exception):
            await repo.create_clip(
                track_id=track.id,
                clip_type="video",
                start_time=5000,
                end_time=3000,  # Less than start_time
            )

    async def test_list_clips_for_track(self, repo, sample_draft):
        """Test getting clips for a track ordered by start_time."""
        track = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="video",
        )
        
        await repo.create_clip(track_id=track.id, clip_type="video", start_time=2000, end_time=3000)
        await repo.create_clip(track_id=track.id, clip_type="video", start_time=0, end_time=1000)
        await repo.create_clip(track_id=track.id, clip_type="video", start_time=1000, end_time=2000)
        
        clips = await repo.list_clips_for_track(track.id)
        
        assert len(clips) == 3
        assert clips[0].start_time == 0
        assert clips[1].start_time == 1000
        assert clips[2].start_time == 2000

    async def test_move_clip(self, repo, sample_draft):
        """Test moving a clip to a different track and time."""
        track1 = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        track2 = await repo.create_track(draft_id=sample_draft.id, track_index=1, track_type="video")
        
        clip = await repo.create_clip(
            track_id=track1.id,
            clip_type="video",
            start_time=0,
            end_time=1000,
        )
        
        # Move to track2 at different time (duration preserved)
        moved = await repo.move_clip(
            clip_id=clip.id,
            new_track_id=track2.id,
            new_start_time=2000,
        )
        
        assert moved is not None
        assert moved.track_id == track2.id
        assert moved.start_time == 2000
        assert moved.end_time == 3000  # Duration preserved (1000ms)
        
        # Verify clip is no longer on track1
        clips1 = await repo.list_clips_for_track(track1.id)
        assert len(clips1) == 0
        
        # Verify clip is on track2
        clips2 = await repo.list_clips_for_track(track2.id)
        assert len(clips2) == 1
        assert clips2[0].id == clip.id

    async def test_move_clip_same_track_different_time(self, repo, sample_draft):
        """Test moving a clip within the same track."""
        track = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        
        clip = await repo.create_clip(
            track_id=track.id,
            clip_type="video",
            start_time=0,
            end_time=1000,
        )
        
        moved = await repo.move_clip(
            clip_id=clip.id,
            new_track_id=track.id,  # Same track
            new_start_time=2000,
        )
        
        assert moved.start_time == 2000
        assert moved.end_time == 3000  # Duration preserved
        assert moved.track_id == track.id

    async def test_delete_clip(self, repo, sample_draft):
        """Test deleting a clip."""
        track = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        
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


class TestTimelineSourceReferences:
    """Tests for immutable source references in timeline clips."""

    async def test_clip_source_ref_to_source_record(self, repo, sample_draft):
        """Test clip referencing a SourceRecord."""
        track = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        
        clip = await repo.create_clip(
            track_id=track.id,
            clip_type="video",
            source_ref_id="source-record-uuid-123",
            source_ref_type="source_record",
            start_time=0,
            end_time=5000,
            source_start=0,
            source_end=5000,
        )
        
        assert clip.source_ref_id == "source-record-uuid-123"
        assert clip.source_ref_type == "source_record"

    async def test_clip_source_ref_to_clip_candidate(self, repo, sample_draft):
        """Test clip referencing a ClipCandidate."""
        track = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="broll")
        
        clip = await repo.create_clip(
            track_id=track.id,
            clip_type="broll",
            source_ref_id="clip-candidate-uuid-456",
            source_ref_type="clip_candidate",
            start_time=0,
            end_time=3000,
            source_start=1000,
            source_end=4000,
        )
        
        assert clip.source_ref_id == "clip-candidate-uuid-456"
        assert clip.source_ref_type == "clip_candidate"

    async def test_clip_source_ref_to_media_asset(self, repo, sample_draft):
        """Test clip referencing a MediaAsset directly."""
        track = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        
        clip = await repo.create_clip(
            track_id=track.id,
            clip_type="video",
            source_ref_id="media-asset-uuid-789",
            source_ref_type="media_asset",
            start_time=0,
            end_time=2000,
            source_start=0,
            source_end=2000,
        )
        
        assert clip.source_ref_id == "media-asset-uuid-789"
        assert clip.source_ref_type == "media_asset"

    async def test_clip_without_source_ref(self, repo, sample_draft):
        """Test clip with no source reference (e.g., generated effect)."""
        track = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="effects")
        
        clip = await repo.create_clip(
            track_id=track.id,
            clip_type="effect",
            source_ref_id=None,
            source_ref_type=None,
            start_time=0,
            end_time=1000,
            properties={"effect_type": "blur", "intensity": 0.5},
        )
        
        assert clip.source_ref_id is None
        assert clip.source_ref_type is None
        assert clip.properties == {"effect_type": "blur", "intensity": 0.5}


class TestTimelineOrderingAndConstraints:
    """Tests for timeline ordering and constraints."""

    async def test_tracks_ordered_by_track_index(self, repo, sample_draft):
        """Test tracks are always ordered by track_index."""
        await repo.create_track(draft_id=sample_draft.id, track_index=5, track_type="effects")
        await repo.create_track(draft_id=sample_draft.id, track_index=1, track_type="audio")
        await repo.create_track(draft_id=sample_draft.id, track_index=3, track_type="broll")
        
        tracks = await repo.list_tracks_for_draft(sample_draft.id)
        
        assert tracks[0].track_index == 1
        assert tracks[1].track_index == 3
        assert tracks[2].track_index == 5

    async def test_clips_ordered_by_start_time(self, repo, sample_draft):
        """Test clips are always ordered by start_time within a track."""
        track = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        
        await repo.create_clip(track_id=track.id, clip_type="video", start_time=3000, end_time=4000)
        await repo.create_clip(track_id=track.id, clip_type="video", start_time=0, end_time=1000)
        await repo.create_clip(track_id=track.id, clip_type="video", start_time=1000, end_time=2000)
        
        clips = await repo.list_clips_for_track(track.id)
        
        assert clips[0].start_time == 0
        assert clips[1].start_time == 1000
        assert clips[2].start_time == 3000

    async def test_volume_values(self, repo, sample_draft):
        """Test volume values are accepted and stored."""
        track = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=0,
            track_type="audio",
            volume=2.0,  # Max
        )
        assert track.volume == 2.0
        
        track2 = await repo.create_track(
            draft_id=sample_draft.id,
            track_index=1,
            track_type="audio",
            volume=0.0,  # Min
        )
        assert track2.volume == 0.0

    async def test_track_type_check_constraint(self, repo, sample_draft):
        """Test track_type check constraint."""
        valid_types = ["video", "audio", "captions", "broll", "effects"]
        
        for i, track_type in enumerate(valid_types):
            track = await repo.create_track(
                draft_id=sample_draft.id,
                track_index=i,
                track_type=track_type,
            )
            assert track.track_type == track_type
        
        # Invalid type should fail
        with pytest.raises(Exception):
            await repo.create_track(
                draft_id=sample_draft.id,
                track_index=99,
                track_type="invalid",
            )

    async def test_clip_type_check_constraint(self, repo, sample_draft):
        """Test clip_type check constraint."""
        track = await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        valid_types = ["video", "audio", "caption", "broll", "effect"]
        
        for i, clip_type in enumerate(valid_types):
            clip = await repo.create_clip(
                track_id=track.id,
                clip_type=clip_type,
                start_time=i * 1000,
                end_time=(i + 1) * 1000,
            )
            assert clip.clip_type == clip_type
        
        # Invalid type should fail
        with pytest.raises(Exception):
            await repo.create_clip(
                track_id=track.id,
                clip_type="invalid",
                start_time=10000,
                end_time=11000,
            )


class TestTimelineWorkspaceScoping:
    """Tests for workspace-scoped timeline queries."""

    async def test_tracks_isolated_by_draft(self, repo, sample_draft, db_session):
        """Test tracks are isolated by draft."""
        from app.db.models import Draft
        
        # Create another draft
        draft2 = Draft(
            id=str(uuid4()),
            workspace_id="test-workspace",
            source_video_id="video-2",
            title="Draft 2",
            version=1,
            metadata={"created_by": "test-user"},
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db_session.add(draft2)
        await db_session.commit()
        
        # Add tracks to both drafts
        await repo.create_track(draft_id=sample_draft.id, track_index=0, track_type="video")
        await repo.create_track(draft_id=draft2.id, track_index=0, track_type="audio")
        
        tracks1 = await repo.list_tracks_for_draft(sample_draft.id)
        tracks2 = await repo.list_tracks_for_draft(draft2.id)
        
        assert len(tracks1) == 1
        assert tracks1[0].track_type == "video"
        assert len(tracks2) == 1
        assert tracks2[0].track_type == "audio"