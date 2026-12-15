"""Unit tests for Story Export service."""

import pytest
from datetime import UTC, datetime
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

from app.services.story_export import (
    StoryExport,
    ClipStudioSpec,
    ClipStudioTimeline,
    ClipStudioTrack,
    ClipStudioClip,
    ClipStudioClipSource,
    ClipStudioCaption,
    ClipStudioAsset,
    ClipStudioSettings,
    ExportMetadata,
)


class MockStory:
    def __init__(self, **kwargs):
        self.id = kwargs.get("id", uuid4())
        self.title = kwargs.get("title", "Test Story")
        self.logline = kwargs.get("logline", "A test story")
        self.synopsis = kwargs.get("synopsis", "Test synopsis")
        self.genre = kwargs.get("genre", "Drama")
        self.target_audience = kwargs.get("target_audience", "Adults")
        self.content_profile = kwargs.get("content_profile", "screenplay")
        self.version = kwargs.get("version", 1)
        self.template_id = kwargs.get("template_id", uuid4())


class MockBeat:
    def __init__(self, **kwargs):
        self.id = kwargs.get("id", uuid4())
        self.position = kwargs.get("position", 0)
        self.beat_type = kwargs.get("beat_type", "scene")
        self.title = kwargs.get("title", "Test Beat")
        self.description = kwargs.get("description", "Test description")
        self.content = kwargs.get("content", "Test content")
        self.characters = kwargs.get("characters", ["Character 1"])
        self.location = kwargs.get("location", "INT. HOUSE - DAY")
        self.time_of_day = kwargs.get("time_of_day", "DAY")
        self.duration_estimate_minutes = kwargs.get("duration_estimate_minutes", 2)
        self.candidate_id = kwargs.get("candidate_id", uuid4())
        self.metadata = kwargs.get("metadata", {})


class MockCharacter:
    def __init__(self, **kwargs):
        self.id = kwargs.get("id", uuid4())
        self.name = kwargs.get("name", "Test Character")
        self.role = kwargs.get("role", "protagonist")
        self.description = kwargs.get("description", "Test character description")
        self.traits = kwargs.get("traits", {"brave": True, "smart": True})
        self.voice_reference_key = kwargs.get("voice_reference_key", None)
        self.visual_reference_key = kwargs.get("visual_reference_key", None)
        self.metadata = kwargs.get("metadata", {})


class MockCandidate:
    def __init__(self, **kwargs):
        self.id = kwargs.get("id", uuid4())
        self.title = kwargs.get("title", "Test Candidate")
        self.media_asset_id = kwargs.get("media_asset_id", uuid4())
        self.start_time = kwargs.get("start_time", 0.0)
        self.end_time = kwargs.get("end_time", 10.0)
        self.score = kwargs.get("score", 0.9)


class MockMediaAsset:
    def __init__(self, **kwargs):
        self.id = kwargs.get("id", uuid4())
        self.filename = kwargs.get("filename", "test_video.mp4")
        self.mime_type = kwargs.get("mime_type", "video/mp4")
        self.width = kwargs.get("width", 1920)
        self.height = kwargs.get("height", 1080)
        self.duration_seconds = kwargs.get("duration_seconds", 120.0)
        self.fps = kwargs.get("fps", 30.0)


class TestStoryExport:
    """Test StoryExport service."""

    @pytest.fixture
    def export_service(self):
        return StoryExport()

    @pytest.fixture
    def sample_story(self):
        return MockStory()

    @pytest.fixture
    def sample_beats(self, sample_candidates):
        return [
            MockBeat(position=0, title="Opening", duration_estimate_minutes=3, candidate_id=sample_candidates[0].id),
            MockBeat(position=1, title="Inciting Incident", duration_estimate_minutes=2, candidate_id=sample_candidates[1].id),
            MockBeat(position=2, title="Climax", duration_estimate_minutes=5, candidate_id=sample_candidates[2].id),
        ]

    @pytest.fixture
    def sample_characters(self):
        return [
            MockCharacter(name="Hero", role="protagonist"),
            MockCharacter(name="Villain", role="antagonist"),
        ]

    @pytest.fixture
    def sample_media_assets(self):
        asset1 = MockMediaAsset(id=uuid4(), filename="video1.mp4")
        asset2 = MockMediaAsset(id=uuid4(), filename="video2.mp4")
        asset3 = MockMediaAsset(id=uuid4(), filename="video3.mp4")
        return {str(asset1.id): asset1, str(asset2.id): asset2, str(asset3.id): asset3}

    @pytest.fixture
    def sample_candidates(self, sample_media_assets):
        asset_ids = list(sample_media_assets.keys())
        return [
            MockCandidate(title="Candidate 1", media_asset_id=asset_ids[0]),
            MockCandidate(title="Candidate 2", media_asset_id=asset_ids[1]),
            MockCandidate(title="Candidate 3", media_asset_id=asset_ids[2]),
        ]

    @pytest.mark.asyncio
    async def test_build_clip_studio_spec_basic(self, export_service, sample_story, sample_beats, sample_characters):
        """Test building basic Clip Studio spec."""
        spec = await export_service.build_clip_studio_spec(
            story=sample_story,
            beats=sample_beats,
            characters=sample_characters,
            candidates=None,
            media_assets=None,
        )

        assert isinstance(spec, ClipStudioSpec)
        assert spec.timeline.fps == 30.0
        assert spec.timeline.duration_frames > 0
        assert spec.timeline.duration_seconds > 0
        assert len(spec.tracks) == 3  # video, caption, broll
        assert len(spec.assets) == 3  # 2 characters + 1 template

    @pytest.mark.asyncio
    async def test_build_clip_studio_spec_with_candidates_and_assets(
        self, export_service, sample_story, sample_beats, sample_characters, sample_candidates, sample_media_assets
    ):
        """Test building Clip Studio spec with candidates and media assets."""
        spec = await export_service.build_clip_studio_spec(
            story=sample_story,
            beats=sample_beats,
            characters=sample_characters,
            candidates=sample_candidates,
            media_assets=sample_media_assets,
        )

        assert isinstance(spec, ClipStudioSpec)
        assert len(spec.tracks) == 3
        
        # Check video track has clips with sources
        video_track = next((t for t in spec.tracks if t.type == "video"), None)
        assert video_track is not None
        assert len(video_track.clips) == 3
        
        # Check that clips have source media
        for clip in video_track.clips:
            assert clip.source is not None
            assert clip.source.media_asset_id in sample_media_assets

        # Check assets include media, candidates, characters, template
        asset_types = {a.type for a in spec.assets}
        assert "media" in asset_types
        assert "candidate" in asset_types
        assert "character" in asset_types
        assert "template" in asset_types

    @pytest.mark.asyncio
    async def test_build_clip_studio_spec_timeline_calculations(self, export_service, sample_story, sample_beats, sample_characters):
        """Test timeline duration calculations."""
        spec = await export_service.build_clip_studio_spec(
            story=sample_story,
            beats=sample_beats,
            characters=sample_characters,
        )

        # Expected: sum of all beat durations in seconds * fps
        total_minutes = sum(b.duration_estimate_minutes for b in sample_beats)  # 3 + 2 + 5 = 10
        expected_duration_seconds = total_minutes * 60  # 600
        expected_duration_frames = int(expected_duration_seconds * 30)  # 18000
        
        assert spec.timeline.duration_seconds == expected_duration_seconds
        assert spec.timeline.duration_frames == expected_duration_frames

    @pytest.mark.asyncio
    async def test_validate_clip_studio_spec_no_warnings(self, export_service, sample_story, sample_beats, sample_characters, sample_candidates, sample_media_assets):
        """Test validation with no warnings when all clips have sources."""
        spec = await export_service.build_clip_studio_spec(
            story=sample_story,
            beats=sample_beats,
            characters=sample_characters,
            candidates=sample_candidates,
            media_assets=sample_media_assets,
        )

        warnings = await export_service.validate_clip_studio_spec(spec)
        assert len(warnings) == 0

    @pytest.mark.asyncio
    async def test_validate_clip_studio_spec_missing_source_warning(self, export_service, sample_story, sample_beats, sample_characters):
        """Test validation warning when clips have no source media."""
        spec = await export_service.build_clip_studio_spec(
            story=sample_story,
            beats=sample_beats,
            characters=sample_characters,
            candidates=None,
            media_assets=None,
        )

        warnings = await export_service.validate_clip_studio_spec(spec)
        assert len(warnings) > 0
        assert any("no source media candidate" in w for w in warnings)

    @pytest.mark.asyncio
    async def test_validate_clip_studio_spec_duration_warnings(self, export_service, sample_story, sample_characters):
        """Test validation warnings for duration bounds."""
        # Very long story (over 2 hours)
        long_beats = [MockBeat(position=i, duration_estimate_minutes=50) for i in range(3)]  # 150 min > 120 min
        
        spec = await export_service.build_clip_studio_spec(
            story=sample_story,
            beats=long_beats,
            characters=sample_characters,
        )

        warnings = await export_service.validate_clip_studio_spec(spec)
        assert any("exceeds 2 hours" in w for w in warnings)

        # Very short story
        short_beats = [MockBeat(position=0, duration_estimate_minutes=0.01)]  # ~0.6 sec
        
        spec = await export_service.build_clip_studio_spec(
            story=sample_story,
            beats=short_beats,
            characters=sample_characters,
        )

        warnings = await export_service.validate_clip_studio_spec(spec)
        assert any("less than 1 second" in w for w in warnings)

    @pytest.mark.asyncio
    async def test_export_story_returns_spec_and_metadata(
        self, export_service, sample_story, sample_beats, sample_characters, sample_candidates, sample_media_assets
    ):
        """Test export_story returns both spec and metadata."""
        spec, metadata = await export_service.export_story(
            story=sample_story,
            beats=sample_beats,
            characters=sample_characters,
            candidates=sample_candidates,
            media_assets=sample_media_assets,
        )

        assert isinstance(spec, ClipStudioSpec)
        assert isinstance(metadata, ExportMetadata)
        assert metadata.source_story_id == str(sample_story.id)
        assert metadata.source_story_title == sample_story.title
        assert metadata.beat_count == len(sample_beats)
        assert metadata.character_count == len(sample_characters)
        assert metadata.candidate_count == len(sample_candidates)
        assert metadata.total_duration_seconds == spec.timeline.duration_seconds
        assert isinstance(metadata.warnings, list)

    @pytest.mark.asyncio
    async def test_get_export_metadata(self, export_service, sample_story):
        """Test getting export metadata without full spec."""
        metadata = await export_service.get_export_metadata(sample_story)

        assert isinstance(metadata, ExportMetadata)
        assert metadata.source_story_id == str(sample_story.id)
        assert metadata.source_story_title == sample_story.title
        assert metadata.beat_count == 0
        assert metadata.character_count == 0

    @pytest.mark.asyncio
    async def test_get_supported_formats(self, export_service):
        """Test getting supported export formats."""
        formats = await export_service.get_supported_formats()
        assert "clip_studio_json" in formats

    @pytest.mark.asyncio
    async def test_spec_schema_structure(self, export_service, sample_story, sample_beats, sample_characters):
        """Test that spec has correct structure matching EDIT-001 expectations."""
        spec = await export_service.build_clip_studio_spec(
            story=sample_story,
            beats=sample_beats,
            characters=sample_characters,
        )

        # Timeline
        assert hasattr(spec.timeline, "fps")
        assert hasattr(spec.timeline, "duration_frames")
        assert hasattr(spec.timeline, "duration_seconds")
        assert hasattr(spec.timeline, "start_timecode")

        # Tracks
        for track in spec.tracks:
            assert hasattr(track, "id")
            assert hasattr(track, "name")
            assert hasattr(track, "type")
            assert track.type in ["video", "audio", "caption", "broll", "effect"]
            assert hasattr(track, "clips")

        # Clips
        video_track = next((t for t in spec.tracks if t.type == "video"), None)
        for clip in video_track.clips:
            assert hasattr(clip, "id")
            assert hasattr(clip, "track_id")
            assert hasattr(clip, "name")
            assert hasattr(clip, "start_frame")
            assert hasattr(clip, "end_frame")
            assert hasattr(clip, "duration_frames")
            assert hasattr(clip, "metadata")

        # Assets
        for asset in spec.assets:
            assert hasattr(asset, "id")
            assert hasattr(asset, "type")
            assert hasattr(asset, "name")
            assert hasattr(asset, "reference_key")

        # Settings
        assert hasattr(spec.settings, "format")
        assert hasattr(spec.settings, "version")
        assert hasattr(spec.settings, "profile")


class TestClipStudioModels:
    """Test Clip Studio Pydantic models."""

    def test_timeline_model(self):
        """Test ClipStudioTimeline model."""
        timeline = ClipStudioTimeline(
            fps=30.0,
            duration_frames=10800,
            duration_seconds=360.0,
        )
        assert timeline.fps == 30.0
        assert timeline.duration_frames == 10800
        assert timeline.duration_seconds == 360.0

    def test_track_model(self):
        """Test ClipStudioTrack model."""
        track = ClipStudioTrack(
            id="track_1",
            name="Video",
            type="video",
            clips=[],
        )
        assert track.id == "track_1"
        assert track.type == "video"

    def test_clip_model(self):
        """Test ClipStudioClip model."""
        clip = ClipStudioClip(
            id="clip_1",
            track_id="track_1",
            name="Test Clip",
            start_frame=0,
            end_frame=3600,
            duration_frames=3600,
        )
        assert clip.id == "clip_1"
        assert clip.duration_frames == 3600

    def test_clip_source_model(self):
        """Test ClipStudioClipSource model."""
        source = ClipStudioClipSource(
            media_asset_id=str(uuid4()),
            filename="test.mp4",
            mime_type="video/mp4",
            duration_frames=3600,
            duration_seconds=120.0,
        )
        assert source.filename == "test.mp4"

    def test_caption_model(self):
        """Test ClipStudioCaption model."""
        caption = ClipStudioCaption(
            text="Test caption",
            language="en",
            start_offset_frames=0,
            end_offset_frames=3600,
        )
        assert caption.text == "Test caption"
        assert caption.language == "en"

    def test_asset_model(self):
        """Test ClipStudioAsset model."""
        asset = ClipStudioAsset(
            id="asset_1",
            type="character",
            name="Hero",
            reference_key=str(uuid4()),
        )
        assert asset.type == "character"

    def test_settings_model(self):
        """Test ClipStudioSettings model."""
        settings = ClipStudioSettings(
            format="clip_studio_json",
            version="1.0",
            profile="screenplay",
        )
        assert settings.format == "clip_studio_json"

    def test_export_metadata_model(self):
        """Test ExportMetadata model."""
        metadata = ExportMetadata(
            generated_at=datetime.now(UTC),
            source_story_id=str(uuid4()),
            source_story_title="Test Story",
            source_story_version=1,
            source_references={},
            beat_count=5,
            character_count=3,
            candidate_count=5,
            total_duration_seconds=300.0,
            warnings=[],
        )
        assert metadata.beat_count == 5
        assert metadata.character_count == 3