"""End-to-end integration test for full story workflow."""

import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import AsyncClient

from app.db.models import (
    Story,
    StoryTemplate,
    StoryBeat,
    StoryCharacter,
    StoryGeneration,
    MediaAsset,
    ProcessingJob,
)
from app.schemas.story import ClipStudioExportResponse


# Module-level fixtures for TestStoryExportRegression
@pytest.fixture
def workspace_id():
    # Must match the principal's workspace_id in conftest.py
    return "00000000-0000-0000-0000-000000000001"

@pytest.fixture
def user_id():
    # Must match the principal's user_id in conftest.py
    return "test-user-id"


class TestStoryE2E:
    """Full end-to-end integration test for story workflow."""

    @pytest.fixture
    def workspace_id(self):
        # Must match the principal's workspace_id in conftest.py
        return "00000000-0000-0000-0000-000000000001"

    @pytest.fixture
    def user_id(self):
        # Must match the principal's user_id in conftest.py
        return "test-user-id"

    @pytest.fixture
    def template_id(self):
        return str(uuid4())

    @pytest.fixture
    def media_asset_ids(self):
        return [str(uuid4()) for _ in range(5)]

    @pytest.mark.asyncio
    async def test_full_story_workflow(
        self,
        async_client: AsyncClient,
        workspace_id,
        user_id,
        template_id,
        media_asset_ids,
        db_session,
    ):
        """
        Full E2E workflow:
        1. Create story
        2. Generate story content (trigger generation)
        3. Edit beats
        4. Add characters
        5. Export story
        6. Verify exported spec
        """
        
        # ============================================================
        # STEP 1: Create Story
        # ============================================================
        story_id = str(uuid4())
        
        mock_story = MagicMock(spec=Story)
        mock_story.id = story_id
        mock_story.workspace_id = workspace_id
        mock_story.owner_user_id = user_id
        mock_story.template_id = template_id
        mock_story.title = "E2E Test Story"
        mock_story.logline = "A hero's journey"
        mock_story.synopsis = "Full synopsis here"
        mock_story.genre = "Adventure"
        mock_story.target_audience = "Teens"
        mock_story.content_profile = "screenplay"
        mock_story.version = 1
        mock_story.status = "draft"
        mock_story.media_asset_ids = [str(m) for m in media_asset_ids]
        mock_story.generation_config = {}
        mock_story.exported_spec = None
        mock_story.exported_at = None

        # Mock StoryTemplate lookup for story creation
        mock_template = MagicMock(spec=StoryTemplate)
        mock_template.id = template_id
        mock_template.workspace_id = workspace_id
        mock_template.is_system = True
        mock_template.is_public = False
        
        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.create_story.return_value = mock_story
            
            # Mock db.get for StoryTemplate
            with patch.object(db_session, 'get', new_callable=AsyncMock) as mock_db_get:
                mock_db_get.return_value = mock_template

                response = await async_client.post(
                    "/api/v1/stories",
                    json={
                        "workspace_id": str(workspace_id),
                        "template_id": str(template_id),
                        "title": "E2E Test Story",
                        "description": "A hero's journey",
                        "content_profile": "screenplay",
                        "media_asset_ids": [str(m) for m in media_asset_ids],
                    },
                    headers={"Authorization": "Bearer test_token"},
                )

        assert response.status_code == 201
        created_story = response.json()
        assert created_story["title"] == "E2E Test Story"
        assert created_story["id"] == str(story_id)

        # ============================================================
        # STEP 2: Trigger Story Generation
        # ============================================================
        mock_story.status = "generating"
        mock_generation_job_id = str(uuid4())

        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = mock_story
            mock_repo.update_story.return_value = mock_story

            # Mock processing job creation
            with patch("app.api.v1.endpoints.stories.story_generation_task") as mock_task:
                mock_task.delay.return_value = MagicMock(id="task-123")
                
                with patch("app.workers.story_generation_job.compute_identity_hash") as mock_hash:
                    mock_hash.return_value = "hash123"
                    
                    with patch("app.api.v1.endpoints.stories.select") as mock_select:
                        # Use a plain object instead of MagicMock to avoid MagicMock attribute access issues
                        mock_job = type('MockJob', (), {
                            'id': str(mock_generation_job_id),
                            'workspace_id': workspace_id,
                            'status': 'queued',
                            'progress_percent': 0,
                        })()
                        
                        # scalar_one_or_none() is synchronous in SQLAlchemy 2.0 async API
                        mock_job_result = MagicMock()
                        mock_job_result.scalar_one_or_none = MagicMock(return_value=mock_job)
                        db_session.execute = AsyncMock(return_value=mock_job_result)

                        response = await async_client.post(
                            f"/api/v1/stories/{story_id}/generate",
                            json={
                                "template_id": str(template_id),
                                "candidate_media_asset_ids": [str(m) for m in media_asset_ids[:3]],
                                "provider": "openai",
                                "model": "gpt-4",
                            },
                            headers={"Authorization": "Bearer test_token"},
                        )

        assert response.status_code == 202
        generation_response = response.json()
        assert "job_id" in generation_response
        assert generation_response["status"] == "queued"

        # ============================================================
        # STEP 3: Edit Beats (Add/Update beats)
        # ============================================================
        mock_beats = []
        for i in range(4):
            beat = MagicMock(spec=StoryBeat)
            beat.id = str(uuid4())
            beat.story_id = story_id
            beat.position = i
            beat.beat_type = ["setup", "inciting", "climax", "resolution"][i]
            beat.title = f"Beat {i+1}: {['Setup', 'Inciting Incident', 'Climax', 'Resolution'][i]}"
            beat.description = f"Description for beat {i+1}"
            beat.content = f"Content for beat {i+1}"
            beat.characters = ["Hero", "Mentor"] if i < 2 else ["Hero", "Villain"]
            beat.location = "VARIOUS"
            beat.time_of_day = "DAY"
            beat.duration_estimate_minutes = 3
            beat.candidate_id = media_asset_ids[i] if i < len(media_asset_ids) else None
            beat.metadata = {}
            mock_beats.append(beat)

        # Simulate beat creation via API (assuming beats endpoint exists)
        # For E2E, we'll mock the repository to return our beats
        mock_story.status = "review"
        mock_story.beats = mock_beats

        # ============================================================
        # STEP 4: Add Characters
        # ============================================================
        mock_characters = []
        for i, (name, role) in enumerate([("Hero", "protagonist"), ("Mentor", "mentor"), ("Villain", "antagonist")]):
            char = MagicMock(spec=StoryCharacter)
            char.id = str(uuid4())
            char.story_id = story_id
            char.workspace_id = workspace_id
            char.name = name
            char.role = role
            char.description = f"{name} description"
            char.traits = {"brave": True} if role == "protagonist" else {"wise": True} if role == "mentor" else {"cunning": True}
            char.voice_reference_key = None
            char.visual_reference_key = None
            char.metadata = {}
            char.sort_order = i
            mock_characters.append(char)

        mock_story.characters = mock_characters

        # ============================================================
        # STEP 5: Export Story
        # ============================================================
        mock_media_assets = {}
        for i, asset_id in enumerate(media_asset_ids[:4]):
            asset = MagicMock(spec=MediaAsset)
            asset.id = asset_id
            asset.filename = f"scene_{i+1}.mp4"
            asset.mime_type = "video/mp4"
            asset.width = 1920
            asset.height = 1080
            asset.duration_seconds = 180.0  # 3 minutes
            asset.fps = 30.0
            mock_media_assets[str(asset_id)] = asset

        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = mock_story
            mock_repo.list_beats.return_value = mock_beats
            mock_repo.list_characters.return_value = mock_characters
            mock_repo.update_story.return_value = mock_story

            with patch("app.api.v1.endpoints.stories.select") as mock_select:
                mock_scalars = MagicMock()
                mock_scalars.all.return_value = list(mock_media_assets.values())

                mock_result = MagicMock()
                mock_result.scalars.return_value = mock_scalars
                db_session.execute = AsyncMock(return_value=mock_result)

                response = await async_client.post(
                    f"/api/v1/stories/{story_id}/export",
                    json={"format": "clip_studio_json"},
                    headers={"Authorization": "Bearer test_token"},
                )

        assert response.status_code == 200
        export_data = response.json()

        # ============================================================
        # STEP 6: Verify Exported Spec
        # ============================================================
        spec = export_data["spec"]
        metadata = export_data["metadata"]

        # Verify metadata
        assert metadata["source_story_id"] == str(story_id)
        assert metadata["source_story_title"] == "E2E Test Story"
        assert metadata["beat_count"] == 4
        assert metadata["character_count"] == 3
        assert metadata["candidate_count"] == 4
        assert metadata["total_duration_seconds"] > 0

        # Verify spec structure
        assert "timeline" in spec
        assert spec["timeline"]["fps"] == 30.0
        assert spec["timeline"]["duration_seconds"] == metadata["total_duration_seconds"]
        
        # Verify tracks
        assert len(spec["tracks"]) == 3
        track_types = {t["type"] for t in spec["tracks"]}
        assert "video" in track_types
        assert "caption" in track_types
        assert "broll" in track_types

        # Verify video track clips
        video_track = next(t for t in spec["tracks"] if t["type"] == "video")
        assert len(video_track["clips"]) == 4
        
        for i, clip in enumerate(video_track["clips"]):
            assert clip["name"] == mock_beats[i].title
            assert clip["start_frame"] >= 0
            assert clip["end_frame"] > clip["start_frame"]
            assert clip["duration_frames"] > 0
            assert "beat_id" in clip["metadata"]
            assert clip["metadata"]["beat_type"] == mock_beats[i].beat_type

        # Verify caption track
        caption_track = next(t for t in spec["tracks"] if t["type"] == "caption")
        assert len(caption_track["clips"]) == 4

        # Verify assets
        asset_types = {a["type"] for a in spec["assets"]}
        assert "media" in asset_types
        assert "candidate" in asset_types
        assert "character" in asset_types
        assert "template" in asset_types

        # Verify characters in assets
        character_assets = [a for a in spec["assets"] if a["type"] == "character"]
        assert len(character_assets) == 3
        character_names = {a["name"] for a in character_assets}
        assert character_names == {"Hero", "Mentor", "Villain"}

        # Verify settings
        assert spec["settings"]["format"] == "clip_studio_json"
        assert spec["settings"]["profile"] == "screenplay"

        # Verify metadata references
        assert "beats" in metadata["source_references"]
        assert "characters" in metadata["source_references"]
        assert "candidates" in metadata["source_references"]
        assert "media_assets" in metadata["source_references"]
        assert "template" in metadata["source_references"]

        # Verify no critical warnings (all beats have candidates)
        critical_warnings = [w for w in metadata["warnings"] if "no source media candidate" in w]
        assert len(critical_warnings) == 0

        # Verify response can be validated by Pydantic
        export_response = ClipStudioExportResponse(**export_data)
        assert export_response.spec is not None
        assert export_response.metadata is not None

    @pytest.mark.asyncio
    async def test_story_workflow_with_generation_completion(
        self,
        async_client: AsyncClient,
        workspace_id,
        user_id,
        template_id,
        media_asset_ids,
        db_session,
    ):
        """Test workflow where generation completes and updates story."""
        story_id = str(uuid4())
        generation_id = str(uuid4())

        mock_story = MagicMock(spec=Story)
        mock_story.id = story_id
        mock_story.workspace_id = workspace_id
        mock_story.owner_user_id = user_id
        mock_story.template_id = template_id
        mock_story.title = "Generated Story"
        mock_story.content_profile = "screenplay"
        mock_story.version = 1
        mock_story.status = "generating"
        mock_story.beats = []
        mock_story.characters = []

        # Mock completed generation
        mock_generation = MagicMock(spec=StoryGeneration)
        mock_generation.id = generation_id
        mock_generation.story_id = story_id
        mock_generation.status = "completed"
        mock_generation.output_payload = {
            "beats": [
                {"position": 0, "beat_type": "setup", "title": "Opening", "duration_estimate_minutes": 2},
                {"position": 1, "beat_type": "climax", "title": "Climax", "duration_estimate_minutes": 5},
            ],
            "characters": [
                {"name": "Hero", "role": "protagonist"},
                {"name": "Villain", "role": "antagonist"},
            ],
        }

        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = mock_story
            mock_repo.list_beats.return_value = []
            mock_repo.list_characters.return_value = []

            # Simulate SSE completion event - generation completed
            mock_story.status = "review"
            
            # Create beats from generation output
            generated_beats = []
            for i, beat_data in enumerate(mock_generation.output_payload["beats"]):
                beat = MagicMock(spec=StoryBeat)
                beat.id = str(uuid4())
                beat.story_id = story_id
                beat.position = beat_data["position"]
                beat.beat_type = beat_data["beat_type"]
                beat.title = beat_data["title"]
                beat.content = f"Generated content for {beat_data['title']}"
                beat.duration_estimate_minutes = beat_data["duration_estimate_minutes"]
                beat.candidate_id = media_asset_ids[i] if i < len(media_asset_ids) else None
                generated_beats.append(beat)
            
            mock_story.beats = generated_beats
            
            # Create characters from generation output
            generated_chars = []
            for i, char_data in enumerate(mock_generation.output_payload["characters"]):
                char = MagicMock(spec=StoryCharacter)
                char.id = str(uuid4())
                char.story_id = story_id
                char.name = char_data["name"]
                char.role = char_data["role"]
                generated_chars.append(char)
            
            mock_story.characters = generated_chars

            # Now export
            mock_media_assets = {}
            for i, asset_id in enumerate(media_asset_ids[:2]):
                asset = MagicMock(spec=MediaAsset)
                asset.id = asset_id
                asset.filename = f"generated_{i}.mp4"
                asset.mime_type = "video/mp4"
                asset.duration_seconds = beat_data["duration_estimate_minutes"] * 60
                mock_media_assets[str(asset_id)] = asset

            mock_repo.list_beats.return_value = generated_beats
            mock_repo.list_characters.return_value = generated_chars
            mock_repo.update_story.return_value = mock_story

            with patch("app.api.v1.endpoints.stories.select") as mock_select:
                mock_scalars = MagicMock()
                mock_scalars.all.return_value = list(mock_media_assets.values())

                mock_result = MagicMock()
                mock_result.scalars.return_value = mock_scalars
                db_session.execute = AsyncMock(return_value=mock_result)

                response = await async_client.post(
                    f"/api/v1/stories/{story_id}/export",
                    json={"format": "clip_studio_json"},
                    headers={"Authorization": "Bearer test_token"},
                )

        assert response.status_code == 200
        export_data = response.json()
        
        # Verify generated content exported correctly
        spec = export_data["spec"]
        video_track = next(t for t in spec["tracks"] if t["type"] == "video")
        assert len(video_track["clips"]) == 2
        
        clip_titles = [c["name"] for c in video_track["clips"]]
        assert "Opening" in clip_titles
        assert "Climax" in clip_titles


class TestStoryExportRegression:
    """Regression tests for story export."""

    @pytest.mark.asyncio
    async def test_export_preserves_beat_order(
        self,
        async_client: AsyncClient,
        db_session,
        workspace_id,
        user_id,
    ):
        """Test that export preserves beat position order."""
        story_id = str(uuid4())

        mock_story = MagicMock(spec=Story)
        mock_story.id = story_id
        mock_story.workspace_id = workspace_id
        mock_story.owner_user_id = user_id
        mock_story.title = "Order Test Story"
        mock_story.content_profile = "screenplay"
        mock_story.version = 1
        mock_story.status = "draft"

        # Beats in non-sequential position order (should be sorted by position)
        mock_beats = []
        positions = [2, 0, 3, 1]  # Out of order
        for pos in positions:
            beat = MagicMock(spec=StoryBeat)
            beat.id = str(uuid4())
            beat.story_id = story_id
            beat.position = pos
            beat.beat_type = "scene"
            beat.title = f"Beat at position {pos}"
            beat.content = f"Content {pos}"
            beat.duration_estimate_minutes = 2
            beat.candidate_id = uuid4()
            mock_beats.append(beat)

        mock_characters = []

        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = mock_story
            # Return beats sorted by position (as the endpoint does with order_by="position")
            mock_repo.list_beats.return_value = sorted(mock_beats, key=lambda b: b.position)
            mock_repo.list_characters.return_value = mock_characters
            mock_repo.update_story.return_value = mock_story

            with patch("app.api.v1.endpoints.stories.select") as mock_select:
                # Mock db.execute for media assets (called twice - for media_assets and candidates)
                # Use MagicMock for the result chain like working tests
                mock_scalars = MagicMock()
                mock_scalars.all.return_value = []

                mock_result = MagicMock()
                mock_result.scalars.return_value = mock_scalars

                db_session.execute = AsyncMock(return_value=mock_result)

                response = await async_client.post(
                    f"/api/v1/stories/{story_id}/export",
                    json={"format": "clip_studio_json"},
                    headers={"Authorization": "Bearer test_token"},
                )

        assert response.status_code == 200
        spec = response.json()["spec"]
        video_track = next(t for t in spec["tracks"] if t["type"] == "video")
        
        # Clips should be in position order (0, 1, 2, 3)
        clip_positions = [c["metadata"]["position"] for c in video_track["clips"]]
        assert clip_positions == [0, 1, 2, 3]
        
        # Verify start frames are sequential
        start_frames = [c["start_frame"] for c in video_track["clips"]]
        for i in range(1, len(start_frames)):
            assert start_frames[i] >= start_frames[i-1]

    @pytest.mark.asyncio
    async def test_export_handles_missing_optional_fields(
        self,
        async_client: AsyncClient,
        db_session,
        workspace_id,
        user_id,
    ):
        """Test export handles beats with missing optional fields."""
        story_id = str(uuid4())

        mock_story = MagicMock(spec=Story)
        mock_story.id = story_id
        mock_story.workspace_id = "00000000-0000-0000-0000-000000000001"
        mock_story.owner_user_id = "test-user-id"
        mock_story.title = "Minimal Story"
        mock_story.content_profile = "screenplay"
        mock_story.version = 1
        mock_story.status = "draft"
        mock_story.logline = None
        mock_story.synopsis = None
        mock_story.genre = None
        mock_story.target_audience = None

        # Beat with minimal fields
        beat = MagicMock(spec=StoryBeat)
        beat.id = str(uuid4())
        beat.story_id = story_id
        beat.position = 0
        beat.beat_type = "scene"
        beat.title = "Minimal Beat"
        beat.description = None
        beat.content = None
        beat.characters = []
        beat.location = None
        beat.time_of_day = None
        beat.duration_estimate_minutes = None  # No duration
        beat.candidate_id = None
        beat.metadata = {}

        mock_beats = [beat]
        mock_characters = []

        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = mock_story
            mock_repo.list_beats.return_value = mock_beats
            mock_repo.list_characters.return_value = mock_characters
            mock_repo.update_story.return_value = mock_story

            with patch("app.api.v1.endpoints.stories.select") as mock_select:
                # Mock db.execute for media assets
                mock_scalars = MagicMock()
                mock_scalars.all.return_value = []

                mock_result = MagicMock()
                mock_result.scalars.return_value = mock_scalars

                db_session.execute = AsyncMock(return_value=mock_result)

                response = await async_client.post(
                    f"/api/v1/stories/{story_id}/export",
                    json={"format": "clip_studio_json"},
                    headers={"Authorization": "Bearer test_token"},
                )

        assert response.status_code == 200
        spec = response.json()["spec"]
        
        # Should handle None duration gracefully (0 frames)
        video_track = next(t for t in spec["tracks"] if t["type"] == "video")
        clip = video_track["clips"][0]
        assert clip["duration_frames"] == 0
        # Location and time_of_day are not included in metadata when None (only simple types included)
        assert "location" not in clip["metadata"] or clip["metadata"].get("location") is None
        assert "time_of_day" not in clip["metadata"] or clip["metadata"].get("time_of_day") is None