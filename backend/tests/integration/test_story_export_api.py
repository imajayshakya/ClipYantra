"""Integration tests for Story Export API."""

import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import AsyncClient

from app.db.models import Story, StoryBeat, StoryCharacter, MediaAsset
from app.schemas.story import ClipStudioExportRequest, ClipStudioExportResponse


class TestStoryExportAPI:
    """Test story export API endpoints."""

    @pytest.fixture
    def mock_story(self):
        story = MagicMock(spec=Story)
        story.id = uuid4()
        # Match the test principal workspace_id and user_id from conftest.py
        story.workspace_id = uuid4()  # Will be overridden in test
        story.owner_user_id = uuid4()  # Will be overridden in test
        story.template_id = uuid4()
        story.title = "Test Story"
        story.logline = "A test story"
        story.synopsis = "Test synopsis"
        story.genre = "Drama"
        story.target_audience = "Adults"
        story.content_profile = "screenplay"
        story.version = 1
        story.status = "draft"
        story.exported_spec = None
        story.exported_at = None
        return story

    @pytest.fixture
    def mock_beats(self, mock_story):
        beats = []
        for i in range(3):
            beat = MagicMock(spec=StoryBeat)
            beat.id = uuid4()
            beat.story_id = mock_story.id
            beat.position = i
            beat.beat_type = "scene"
            beat.title = f"Beat {i+1}"
            beat.description = f"Description {i+1}"
            beat.content = f"Content for beat {i+1}"
            beat.characters = ["Hero"]
            beat.location = "INT. HOUSE - DAY"
            beat.time_of_day = "DAY"
            beat.duration_estimate_minutes = 2
            beat.candidate_id = uuid4()
            beat.metadata = {}
            beats.append(beat)
        return beats

    @pytest.fixture
    def mock_characters(self, mock_story):
        characters = []
        for i in range(2):
            char = MagicMock(spec=StoryCharacter)
            char.id = uuid4()
            char.story_id = mock_story.id
            char.workspace_id = mock_story.workspace_id
            char.name = f"Character {i+1}"
            char.role = "protagonist" if i == 0 else "antagonist"
            char.description = f"Description {i+1}"
            char.traits = {"brave": True}
            char.voice_reference_key = None
            char.visual_reference_key = None
            char.metadata = {}
            char.sort_order = i
            characters.append(char)
        return characters

    @pytest.fixture
    def mock_media_assets(self, mock_beats):
        assets = {}
        for beat in mock_beats:
            asset = MagicMock(spec=MediaAsset)
            asset.id = beat.candidate_id
            asset.media_asset_id = beat.candidate_id  # Needed by export service
            # Add candidate-specific attributes that export service expects
            asset.title = f"Candidate for {beat.title}"
            asset.start_time = 0.0
            asset.end_time = 120.0
            asset.score = 0.9
            asset.filename = f"video_{beat.id}.mp4"
            asset.mime_type = "video/mp4"
            asset.width = 1920
            asset.height = 1080
            asset.duration_seconds = 120.0
            asset.fps = 30.0
            assets[str(asset.id)] = asset
        return assets

    @pytest.mark.asyncio
    async def test_export_story_success(
        self,
        async_client: AsyncClient,
        mock_story,
        mock_beats,
        mock_characters,
        mock_media_assets,
        db_session,
    ):
        """Test successful story export."""
        # Set story workspace and owner to match test principal from conftest.py
        # principal has user_id="test-user-id", workspace_id="00000000-0000-0000-0000-000000000001"
        mock_story.workspace_id = "00000000-0000-0000-0000-000000000001"
        mock_story.owner_user_id = "test-user-id"

        # Also update beats to match story_id
        for beat in mock_beats:
            beat.story_id = mock_story.id

        # Mock repository methods and db.execute for media assets
        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = mock_story
            mock_repo.list_beats.return_value = mock_beats
            mock_repo.list_characters.return_value = mock_characters
            mock_repo.update_story.return_value = mock_story

            # Mock db.execute for media assets (called twice - for media_assets and candidates)
            # Need to properly mock the async result chain: execute -> scalars() -> all()
            mock_scalars = MagicMock()
            mock_scalars.all.return_value = list(mock_media_assets.values())
            
            mock_result = MagicMock()
            mock_result.scalars.return_value = mock_scalars
            
            db_session.execute = AsyncMock(return_value=mock_result)

            response = await async_client.post(
                f"/api/v1/stories/{mock_story.id}/export",
                json={"format": "clip_studio_json"},
                headers={"Authorization": "Bearer test_token"},
            )

        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "spec" in data
        assert "metadata" in data
        assert data["spec"]["timeline"]["fps"] == 30.0
        assert data["spec"]["timeline"]["duration_seconds"] > 0
        assert len(data["spec"]["tracks"]) == 3
        
        # Verify metadata
        assert data["metadata"]["beat_count"] == 3
        assert data["metadata"]["character_count"] == 2
        assert data["metadata"]["candidate_count"] == 3
        assert data["metadata"]["total_duration_seconds"] > 0

    @pytest.mark.asyncio
    async def test_export_story_not_found(self, async_client, db_session):
        """Test export with non-existent story."""
        story_id = uuid4()
        
        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = None

            response = await async_client.post(
                f"/api/v1/stories/{story_id}/export",
                json={"format": "clip_studio_json"},
                headers={"Authorization": "Bearer test_token"},
            )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_export_story_unauthorized_workspace(
        self, async_client, mock_story, db_session
    ):
        """Test export with wrong workspace."""
        mock_story.workspace_id = uuid4()  # Different workspace
        
        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = mock_story

            response = await async_client.post(
                f"/api/v1/stories/{mock_story.id}/export",
                json={"format": "clip_studio_json"},
                headers={"Authorization": "Bearer test_token"},
            )

        assert response.status_code == 403
        assert "access denied" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_export_story_validation_warnings(
        self,
        async_client: AsyncClient,
        mock_story,
        mock_characters,
        db_session,
    ):
        """Test export with validation warnings (no candidates)."""
        # Beats without candidates
        beats = []
        for i in range(2):
            beat = MagicMock(spec=StoryBeat)
            beat.id = uuid4()
            beat.story_id = mock_story.id
            beat.position = i
            beat.beat_type = "scene"
            beat.title = f"Beat {i+1}"
            beat.description = f"Description {i+1}"
            beat.content = f"Content for beat {i+1}"
            beat.characters = ["Hero"]
            beat.location = "INT. HOUSE - DAY"
            beat.time_of_day = "DAY"
            beat.duration_estimate_minutes = 2
            beat.candidate_id = None  # No candidate
            beat.metadata = {}
            beats.append(beat)

        # Set story workspace and owner to match test principal from conftest.py
        mock_story.workspace_id = "00000000-0000-0000-0000-000000000001"
        mock_story.owner_user_id = "test-user-id"

        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = mock_story
            mock_repo.list_beats.return_value = beats
            mock_repo.list_characters.return_value = mock_characters
            mock_repo.update_story.return_value = mock_story

            # Mock empty media assets
            mock_scalars = MagicMock()
            mock_scalars.all.return_value = []
            
            mock_result = MagicMock()
            mock_result.scalars.return_value = mock_scalars
            
            db_session.execute = AsyncMock(return_value=mock_result)

            response = await async_client.post(
                f"/api/v1/stories/{mock_story.id}/export",
                json={"format": "clip_studio_json"},
                headers={"Authorization": "Bearer test_token"},
            )

        assert response.status_code == 200
        data = response.json()
        
        # Should have warnings about missing source media
        assert "warnings" in data["metadata"]
        assert len(data["metadata"]["warnings"]) > 0
        assert any("no source media candidate" in w for w in data["metadata"]["warnings"])

    @pytest.mark.asyncio
    async def test_export_story_response_schema(
        self,
        async_client: AsyncClient,
        mock_story,
        mock_beats,
        mock_characters,
        mock_media_assets,
        db_session,
    ):
        """Test export response matches ClipStudioExportResponse schema."""
        # Set story workspace and owner to match test principal
        mock_story.workspace_id = "00000000-0000-0000-0000-000000000001"
        mock_story.owner_user_id = "test-user-id"
        for beat in mock_beats:
            beat.story_id = mock_story.id

        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = mock_story
            mock_repo.list_beats.return_value = mock_beats
            mock_repo.list_characters.return_value = mock_characters
            mock_repo.update_story.return_value = mock_story

            # Mock db.execute for media assets
            mock_scalars = MagicMock()
            mock_scalars.all.return_value = list(mock_media_assets.values())
            
            mock_result = MagicMock()
            mock_result.scalars.return_value = mock_scalars
            
            db_session.execute = AsyncMock(return_value=mock_result)

            response = await async_client.post(
                f"/api/v1/stories/{mock_story.id}/export",
                json={"format": "clip_studio_json"},
                headers={"Authorization": "Bearer test_token"},
            )

        assert response.status_code == 200
        data = response.json()
        
        # Verify response can be parsed by Pydantic model
        export_response = ClipStudioExportResponse(**data)
        assert export_response.spec is not None
        assert export_response.metadata is not None
        assert isinstance(export_response.download_url, (str, type(None)))


class TestStoryExportEdgeCases:
    """Test edge cases for story export."""

    @pytest.fixture
    def mock_story(self):
        from uuid import uuid4
        from unittest.mock import MagicMock
        from app.db.models import Story
        story = MagicMock(spec=Story)
        story.id = uuid4()
        story.workspace_id = "00000000-0000-0000-0000-000000000001"
        story.owner_user_id = "test-user-id"
        story.template_id = uuid4()
        story.title = "Test Story"
        story.logline = "A test story"
        story.synopsis = "Test synopsis"
        story.genre = "Drama"
        story.target_audience = "Adults"
        story.content_profile = "screenplay"
        story.version = 1
        story.status = "draft"
        story.exported_spec = None
        story.exported_at = None
        return story

    @pytest.fixture
    def mock_characters(self, mock_story):
        from uuid import uuid4
        from unittest.mock import MagicMock
        from app.db.models import StoryCharacter
        characters = []
        for i in range(2):
            char = MagicMock(spec=StoryCharacter)
            char.id = uuid4()
            char.story_id = mock_story.id
            char.workspace_id = mock_story.workspace_id
            char.name = f"Character {i+1}"
            char.role = "protagonist" if i == 0 else "antagonist"
            char.description = f"Description {i+1}"
            char.traits = {"brave": True}
            char.voice_reference_key = None
            char.visual_reference_key = None
            char.metadata = {}
            char.sort_order = i
            characters.append(char)
        return characters

    @pytest.mark.asyncio
    async def test_export_empty_story(
        self,
        async_client: AsyncClient,
        mock_story,
        mock_characters,
        db_session,
    ):
        """Test export with no beats."""
        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = mock_story
            mock_repo.list_beats.return_value = []  # No beats
            mock_repo.list_characters.return_value = mock_characters
            mock_repo.update_story.return_value = mock_story

            # Mock empty media assets
            mock_scalars = MagicMock()
            mock_scalars.all.return_value = []
            
            mock_result = MagicMock()
            mock_result.scalars.return_value = mock_scalars
            
            db_session.execute = AsyncMock(return_value=mock_result)

            response = await async_client.post(
                f"/api/v1/stories/{mock_story.id}/export",
                json={"format": "clip_studio_json"},
                headers={"Authorization": "Bearer test_token"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["metadata"]["beat_count"] == 0
        assert data["metadata"]["total_duration_seconds"] == 0
        # Should have duration warning
        assert any("less than 1 second" in w for w in data["metadata"]["warnings"])

    @pytest.mark.asyncio
    async def test_export_long_story_warning(
        self,
        async_client: AsyncClient,
        mock_story,
        mock_characters,
        db_session,
    ):
        """Test export warning for very long story (>2 hours)."""
        # Create beats totaling > 2 hours (120 minutes)
        beats = []
        for i in range(10):
            beat = MagicMock(spec=StoryBeat)
            beat.id = uuid4()
            beat.story_id = mock_story.id
            beat.position = i
            beat.beat_type = "scene"
            beat.title = f"Beat {i+1}"
            beat.description = f"Description {i+1}"
            beat.content = f"Content for beat {i+1}"
            beat.characters = ["Hero"]
            beat.location = "INT. HOUSE - DAY"
            beat.time_of_day = "DAY"
            beat.duration_estimate_minutes = 15  # 10 * 15 = 150 minutes > 120
            beat.candidate_id = uuid4()
            beat.metadata = {}
            beats.append(beat)

        with patch("app.api.v1.endpoints.stories.StoryRepository") as mock_repo_class:
            mock_repo = AsyncMock()
            mock_repo_class.return_value = mock_repo
            mock_repo.get_story_by_id.return_value = mock_story
            mock_repo.list_beats.return_value = beats
            mock_repo.list_characters.return_value = mock_characters
            mock_repo.update_story.return_value = mock_story

            # Mock empty media assets
            mock_scalars = MagicMock()
            mock_scalars.all.return_value = []
            
            mock_result = MagicMock()
            mock_result.scalars.return_value = mock_scalars
            
            db_session.execute = AsyncMock(return_value=mock_result)

            response = await async_client.post(
                f"/api/v1/stories/{mock_story.id}/export",
                json={"format": "clip_studio_json"},
                headers={"Authorization": "Bearer test_token"},
            )

        assert response.status_code == 200
        data = response.json()
        assert any("exceeds 2 hours" in w for w in data["metadata"]["warnings"])