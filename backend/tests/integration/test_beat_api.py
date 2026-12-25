"""Integration tests for Beat API endpoints."""

import pytest
import pytest_asyncio
from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient
from starlette import status

from app.db.models import (
    MediaAsset,
    SourceRecord,
    Story,
    StoryBeat,
    StoryTemplate,
    StoryCharacter,
    User,
    Workspace,
    WorkspaceMember,
)
from app.services.auth import hash_password, AuthPrincipal
from app.core.config import Settings


# Fixture constants
TEST_WORKSPACE_ID = "00000000-0000-0000-0000-000000000001"
TEST_USER_ID = "test-user-id"
TEST_USER_EMAIL = "test@example.com"
TEST_USER_PASSWORD = "test-password"


@pytest_asyncio.fixture
async def sample_story(db_session):
    """Create a sample story for testing. Returns story_id, template_id."""
    template = StoryTemplate(
        id=str(uuid4()),
        workspace_id=TEST_WORKSPACE_ID,
        name="Test Template",
        description="A test template",
        category="screenplay",
        structure={"acts": 3, "beats_per_act": [2, 2, 2]},
        default_characters=[],
        default_beats=[],
        is_public=False,
        is_system=True,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db_session.add(template)
    
    story = Story(
        id=str(uuid4()),
        workspace_id=TEST_WORKSPACE_ID,
        owner_user_id=TEST_USER_ID,
        template_id=template.id,
        title="Test Story",
        logline="A hero's journey",
        synopsis="Test synopsis",
        genre="drama",
        target_audience="general",
        target_length_minutes=10,
        status="draft",
        story_metadata={},
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db_session.add(story)
    await db_session.flush()
    return story.id, template.id


@pytest_asyncio.fixture
async def sample_media_asset(db_session):
    """Create a sample media asset for candidate linking."""
    source = SourceRecord(
        id=str(uuid4()),
        workspace_id=TEST_WORKSPACE_ID,
        title="Test Source",
        source_type="local_upload",
        status="completed",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db_session.add(source)
    
    asset = MediaAsset(
        id=str(uuid4()),
        workspace_id=TEST_WORKSPACE_ID,
        source_id=source.id,
        storage_key="test/video.mp4",
        checksum="abc123",
        container="mp4",
        video_codec="h264",
        duration_ms=120000,
        width=1920,
        height=1080,
        asset_role="original",
    )
    db_session.add(asset)
    await db_session.flush()
    return asset


@pytest.fixture
def client(db_session, tmp_path, monkeypatch):
    """Create a test client with authentication."""
    import app.core.config as config_module
    from app.main import create_app
    from app.db.session import get_db
    from app.api.dependencies import get_db_session, get_current_workspace_id, get_current_principal
    
    settings = Settings(
        storage_backend="local",
        storage_local_root=str(tmp_path),
        celery_broker_url="memory://",
        celery_result_backend="cache+memory://",
    )
    monkeypatch.setattr(config_module, "get_settings", lambda: settings)
    
    app = create_app()
    
    async def override_get_db():
        yield db_session
    
    def override_get_db_session():
        return db_session
    
    def override_get_current_workspace_id():
        return TEST_WORKSPACE_ID
    
    def override_get_current_principal():
        return AuthPrincipal(
            user_id=TEST_USER_ID,
            workspace_id=TEST_WORKSPACE_ID,
        )
    
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_db_session] = override_get_db_session
    app.dependency_overrides[get_current_workspace_id] = override_get_current_workspace_id
    app.dependency_overrides[get_current_principal] = override_get_current_principal
    
    with TestClient(app) as client:
        yield client
    
    app.dependency_overrides.clear()


@pytest.fixture
def unauthenticated_client(db_session, tmp_path, monkeypatch):
    """Create a test client without authentication."""
    import app.core.config as config_module
    from app.main import create_app
    from app.db.session import get_db
    from app.api.dependencies import get_db_session, get_current_workspace_id, get_current_principal
    from app.core.exceptions import AuthError
    
    settings = Settings(
        storage_backend="local",
        storage_local_root=str(tmp_path),
        celery_broker_url="memory://",
        celery_result_backend="cache+memory://",
    )
    monkeypatch.setattr(config_module, "get_settings", lambda: settings)
    
    app = create_app()
    
    async def override_get_db():
        yield db_session
    
    def override_get_db_session():
        return db_session
    
    def override_get_current_principal():
        raise AuthError(
            code="AUTHENTICATION_FAILED",
            message="Authentication is required",
            status_code=401,
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Don't override get_current_workspace_id - let it call get_current_principal and fail
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_db_session] = override_get_db_session
    app.dependency_overrides[get_current_principal] = override_get_current_principal
    
    with TestClient(app) as client:
        yield client
    
    app.dependency_overrides.clear()


class TestBeatAPI:
    """Integration tests for beat endpoints."""

    def test_get_beats_empty(self, client, sample_story):
        """Test getting beats for story with no beats returns empty list."""
        story_id, _ = sample_story
        
        response = client.get(f"/api/v1/stories/{story_id}/beats")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "items" in data
        assert isinstance(data["items"], list)
        assert len(data["items"]) == 0
        assert data["total"] == 0

    def test_create_beat(self, client, sample_story):
        """Test creating a new beat."""
        story_id, _ = sample_story
        
        beat_data = {
            "story_id": story_id,
            "position": 1,
            "beat_type": "opening",
            "title": "Opening Scene",
            "description": "The story begins",
            "content": "Once upon a time...",
            "characters": ["hero"],
            "location": "Forest",
            "time_of_day": "dawn",
            "duration_estimate_minutes": 5,
        }
        
        response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json=beat_data,
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["title"] == "Opening Scene"
        assert data["beat_type"] == "opening"
        assert data["position"] == 1
        assert data["story_id"] == story_id
        assert "id" in data

    def test_create_beat_with_candidate(self, client, sample_story, sample_media_asset):
        """Test creating a beat with candidate link."""
        story_id, _ = sample_story
        
        beat_data = {
            "story_id": story_id,
            "position": 1,
            "beat_type": "opening",
            "title": "Opening Scene",
            "candidate_id": sample_media_asset.id,
        }
        
        response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json=beat_data,
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["candidate_id"] == sample_media_asset.id

    def test_create_beat_invalid_position(self, client, sample_story):
        """Test creating beat with duplicate position fails."""
        story_id, _ = sample_story
        
        # Create first beat
        beat_data = {
            "story_id": story_id,
            "position": 1,
            "beat_type": "opening",
            "title": "Beat 1",
        }
        client.post(f"/api/v1/stories/{story_id}/beats", json=beat_data)
        
        # Try to create second beat with same position
        beat_data2 = {
            "story_id": story_id,
            "position": 1,
            "beat_type": "middle",
            "title": "Beat 2",
        }
        
        response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json=beat_data2,
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "position" in response.json()["detail"].lower()

    def test_get_beats_ordered(self, client, sample_story):
        """Test beats are returned ordered by position."""
        story_id, _ = sample_story
        
        # Create beats in reverse order
        for pos, title in [(3, "Third"), (1, "First"), (2, "Second")]:
            client.post(
                f"/api/v1/stories/{story_id}/beats",
                json={"story_id": story_id, "position": pos, "beat_type": "scene", "title": title},
            )
        
        response = client.get(f"/api/v1/stories/{story_id}/beats")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "items" in data
        assert len(data["items"]) == 3
        assert data["items"][0]["title"] == "First"
        assert data["items"][1]["title"] == "Second"
        assert data["items"][2]["title"] == "Third"

    def test_get_beat_by_id(self, client, sample_story):
        """Test getting a single beat by ID."""
        story_id, _ = sample_story
        
        create_response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json={"story_id": story_id, "position": 1, "beat_type": "opening", "title": "Test Beat"},
        )
        beat_id = create_response.json()["id"]
        
        response = client.get(f"/api/v1/stories/{story_id}/beats/{beat_id}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == beat_id
        assert data["title"] == "Test Beat"

    def test_get_beat_not_found(self, client, sample_story):
        """Test getting non-existent beat returns 404."""
        story_id, _ = sample_story
        fake_id = str(uuid4())
        
        response = client.get(f"/api/v1/stories/{story_id}/beats/{fake_id}")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_update_beat(self, client, sample_story):
        """Test updating a beat."""
        story_id, _ = sample_story
        
        create_response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json={"story_id": story_id, "position": 1, "beat_type": "opening", "title": "Original"},
        )
        beat_id = create_response.json()["id"]
        
        update_data = {
            "title": "Updated Title",
            "beat_type": "climax",
            "duration_estimate_minutes": 10,
        }
        
        response = client.patch(
            f"/api/v1/stories/{story_id}/beats/{beat_id}",
            json=update_data,
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["title"] == "Updated Title"
        assert data["beat_type"] == "climax"
        assert data["duration_estimate_minutes"] == 10

    def test_update_beat_not_found(self, client, sample_story):
        """Test updating non-existent beat returns 404."""
        story_id, _ = sample_story
        fake_id = str(uuid4())
        
        response = client.patch(
            f"/api/v1/stories/{story_id}/beats/{fake_id}",
            json={"title": "New Title"},
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_beat(self, client, sample_story):
        """Test deleting a beat."""
        story_id, _ = sample_story
        
        create_response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json={"story_id": story_id, "position": 1, "beat_type": "opening", "title": "To Delete"},
        )
        beat_id = create_response.json()["id"]
        
        response = client.delete(f"/api/v1/stories/{story_id}/beats/{beat_id}")
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        
        # Verify deleted
        get_response = client.get(f"/api/v1/stories/{story_id}/beats/{beat_id}")
        assert get_response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_beat_not_found(self, client, sample_story):
        """Test deleting non-existent beat returns 404."""
        story_id, _ = sample_story
        fake_id = str(uuid4())
        
        response = client.delete(f"/api/v1/stories/{story_id}/beats/{fake_id}")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_reorder_beats(self, client, sample_story):
        """Test reordering beats via drag-drop."""
        story_id, _ = sample_story
        
        # Create 3 beats
        beats = []
        for pos, title in [(1, "Beat 1"), (2, "Beat 2"), (3, "Beat 3")]:
            resp = client.post(
                f"/api/v1/stories/{story_id}/beats",
                json={"story_id": story_id, "position": pos, "beat_type": "scene", "title": title},
            )
            beats.append(resp.json())
        
        # Reorder: move beat 3 to position 1
        reorder_data = [
            {"beat_id": beats[2]["id"], "position": 1},  # Beat 3 -> pos 1
            {"beat_id": beats[0]["id"], "position": 2},  # Beat 1 -> pos 2
            {"beat_id": beats[1]["id"], "position": 3},  # Beat 2 -> pos 3
        ]
        
        response = client.post(
            f"/api/v1/stories/{story_id}/beats/reorder",
            json=reorder_data,
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["message"] == "Beats reordered successfully"
        
        # Verify new order by fetching beats
        get_response = client.get(f"/api/v1/stories/{story_id}/beats")
        get_data = get_response.json()
        assert "items" in get_data
        assert len(get_data["items"]) == 3
        assert get_data["items"][0]["title"] == "Beat 3"
        assert get_data["items"][1]["title"] == "Beat 1"
        assert get_data["items"][2]["title"] == "Beat 2"

    def test_reorder_beats_partial(self, client, sample_story):
        """Test partial reorder (only some beats moved)."""
        story_id, _ = sample_story
        
        # Create 3 beats
        beats = []
        for pos, title in [(1, "Beat 1"), (2, "Beat 2"), (3, "Beat 3")]:
            resp = client.post(
                f"/api/v1/stories/{story_id}/beats",
                json={"story_id": story_id, "position": pos, "beat_type": "scene", "title": title},
            )
            beats.append(resp.json())
        
        # Only move beat 3 to position 1
        reorder_data = [
            {"beat_id": beats[2]["id"], "position": 1},
        ]
        
        response = client.post(
            f"/api/v1/stories/{story_id}/beats/reorder",
            json=reorder_data,
        )
        
        assert response.status_code == status.HTTP_200_OK
        
        # Verify all beats still exist and order is correct
        get_response = client.get(f"/api/v1/stories/{story_id}/beats")
        data = get_response.json()
        assert "items" in data
        assert data["items"][0]["title"] == "Beat 3"
        assert data["items"][1]["title"] == "Beat 1"
        assert data["items"][2]["title"] == "Beat 2"

    def test_link_candidate_to_beat(self, client, sample_story, sample_media_asset):
        """Test linking a media candidate to a beat."""
        story_id, _ = sample_story
        
        create_response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json={"story_id": story_id, "position": 1, "beat_type": "scene", "title": "Beat"},
        )
        beat_id = create_response.json()["id"]
        
        link_data = {"candidate_id": sample_media_asset.id}
        
        response = client.post(
            f"/api/v1/stories/{story_id}/beats/{beat_id}/candidate",
            json=link_data,
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["candidate_id"] == sample_media_asset.id

    def test_link_candidate_replace(self, client, sample_story, sample_media_asset, db_session):
        """Test replacing a candidate on a beat."""
        story_id, _ = sample_story
        
        # Create another asset
        source2 = SourceRecord(
            id=str(uuid4()),
            workspace_id=TEST_WORKSPACE_ID,
            title="Test Source 2",
            source_type="local_upload",
            status="completed",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db_session.add(source2)
        
        asset2 = MediaAsset(
            id=str(uuid4()),
            workspace_id=TEST_WORKSPACE_ID,
            source_id=source2.id,
            storage_key="test/video2.mp4",
            checksum="def456",
            container="mp4",
            video_codec="h264",
            duration_ms=120000,
            width=1920,
            height=1080,
            asset_role="original",
        )
        db_session.add(asset2)
        db_session.flush()
        
        # Create beat with first candidate
        create_response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json={"story_id": story_id, "position": 1, "beat_type": "scene", "title": "Beat", "candidate_id": sample_media_asset.id},
        )
        beat_id = create_response.json()["id"]
        
        # Replace with second candidate
        link_data = {"candidate_id": asset2.id}
        
        response = client.post(
            f"/api/v1/stories/{story_id}/beats/{beat_id}/candidate",
            json=link_data,
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["candidate_id"] == asset2.id

    def test_unlink_candidate_from_beat(self, client, sample_story, sample_media_asset):
        """Test unlinking a candidate from a beat."""
        story_id, _ = sample_story
        
        create_response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json={"story_id": story_id, "position": 1, "beat_type": "scene", "title": "Beat", "candidate_id": sample_media_asset.id},
        )
        beat_id = create_response.json()["id"]
        
        response = client.delete(
            f"/api/v1/stories/{story_id}/beats/{beat_id}/candidate",
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["candidate_id"] is None

    def test_unlink_candidate_not_linked(self, client, sample_story):
        """Test unlinking candidate from beat without candidate returns 400."""
        story_id, _ = sample_story
        
        create_response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json={"story_id": story_id, "position": 1, "beat_type": "scene", "title": "Beat"},
        )
        beat_id = create_response.json()["id"]
        
        response = client.delete(
            f"/api/v1/stories/{story_id}/beats/{beat_id}/candidate",
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_beat_not_found(self, client, sample_story):
        """Test operations on non-existent beat return 404."""
        story_id, _ = sample_story
        fake_id = str(uuid4())
        
        # Test update
        response = client.patch(
            f"/api/v1/stories/{story_id}/beats/{fake_id}",
            json={"title": "New"},
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        # Test delete
        response = client.delete(
            f"/api/v1/stories/{story_id}/beats/{fake_id}",
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        # Test link candidate
        response = client.post(
            f"/api/v1/stories/{story_id}/beats/{fake_id}/candidate",
            json={"candidate_id": str(uuid4())},
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        # Test unlink candidate
        response = client.delete(
            f"/api/v1/stories/{story_id}/beats/{fake_id}/candidate",
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_story_not_found(self, client):
        """Test operations on non-existent story return 404."""
        fake_id = str(uuid4())
        
        response = client.get(f"/api/v1/stories/{fake_id}/beats")
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        response = client.post(
            f"/api/v1/stories/{fake_id}/beats",
            json={"story_id": fake_id, "position": 1, "beat_type": "scene", "title": "Beat"},
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_unauthorized_access(self, unauthenticated_client, sample_story):
        """Test endpoints require authentication."""
        story_id, _ = sample_story
        
        response = unauthenticated_client.get(f"/api/v1/stories/{story_id}/beats")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        response = unauthenticated_client.post(
            f"/api/v1/stories/{story_id}/beats",
            json={"story_id": story_id, "position": 1, "beat_type": "scene", "title": "Beat"},
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_candidate_not_found(self, client, sample_story):
        """Test linking non-existent candidate returns 404."""
        story_id, _ = sample_story
        
        create_response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json={"story_id": story_id, "position": 1, "beat_type": "scene", "title": "Beat"},
        )
        beat_id = create_response.json()["id"]
        
        response = client.post(
            f"/api/v1/stories/{story_id}/beats/{beat_id}/candidate",
            json={"candidate_id": str(uuid4())},
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_candidate_wrong_workspace(self, client, sample_story, db_session):
        """Test linking candidate from different workspace returns 403."""
        story_id, _ = sample_story
        
        # Create asset in different workspace
        other_workspace = "00000000-0000-0000-0000-000000000002"
        source = SourceRecord(
            id=str(uuid4()),
            workspace_id=other_workspace,
            title="Other Source",
            source_type="local_upload",
            status="completed",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db_session.add(source)
        
        asset = MediaAsset(
            id=str(uuid4()),
            workspace_id=other_workspace,
            source_id=source.id,
            storage_key="test/other.mp4",
            checksum="ghi789",
            container="mp4",
            video_codec="h264",
            duration_ms=120000,
            width=1920,
            height=1080,
            asset_role="original",
        )
        db_session.add(asset)
        db_session.flush()
        
        create_response = client.post(
            f"/api/v1/stories/{story_id}/beats",
            json={"story_id": story_id, "position": 1, "beat_type": "scene", "title": "Beat"},
        )
        beat_id = create_response.json()["id"]
        
        response = client.post(
            f"/api/v1/stories/{story_id}/beats/{beat_id}/candidate",
            json={"candidate_id": asset.id},
        )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN