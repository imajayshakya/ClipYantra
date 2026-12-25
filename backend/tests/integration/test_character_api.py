"""Integration tests for Character API endpoints."""

import json
import pytest
import pytest_asyncio
from datetime import UTC, datetime
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_db_session, get_current_workspace_id
from app.core.config import Settings
from app.db.base import Base
from app.db.models import (
    MediaAsset,
    ProcessingJob,
    SourceRecord,
    Story,
    StoryBeat,
    StoryTemplate,
    StoryCharacter,
    User,
    WorkspaceMember,
)
from app.core.config import get_settings
from app.services.auth import hash_password, issue_access_token


# Test database URLs (in-memory SQLite for fast tests)
TEST_DATABASE_URL_SYNC = "sqlite:///:memory:"

# Fixture constants
TEST_WORKSPACE_ID = "00000000-0000-0000-0000-000000000001"
TEST_USER_ID = "test-user-id"
TEST_USER_EMAIL = "test@example.com"
TEST_USER_PASSWORD = "test-password-123"


@pytest_asyncio.fixture
async def db_session():
    """Create an in-memory SQLite database session for testing."""
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
    
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        poolclass=StaticPool,
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    async with async_session() as session:
        yield session
    
    await engine.dispose()


@pytest_asyncio.fixture
async def auth_headers(db_session):
    """Create authenticated user and return headers."""
    # Create user
    user = User(
        id=TEST_USER_ID,
        email=TEST_USER_EMAIL,
        password_hash=hash_password(TEST_USER_PASSWORD),
        is_active=True,
        created_at=datetime.now(UTC),
    )
    db_session.add(user)
    
    # Create workspace membership
    membership = WorkspaceMember(
        id=str(uuid4()),
        user_id=TEST_USER_ID,
        workspace_id=TEST_WORKSPACE_ID,
        role="owner",
        created_at=datetime.now(UTC),
    )
    db_session.add(membership)
    await db_session.commit()
    
    # Issue token
    token = issue_access_token(user=user, settings=get_settings())
    
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def unauthenticated_client(db_session: AsyncSession) -> TestClient:
    """Create a synchronous HTTP client WITHOUT auth override for testing unauthenticated access."""
    from app.api.dependencies import get_current_principal
    from app.core.exceptions import register_exception_handlers
    
    # Create a test FastAPI app
    test_app = FastAPI()

    # Import routers here to avoid circular imports
    from app.api.v1.endpoints import story_characters
    test_app.include_router(story_characters.workspace_router, prefix="/api/v1")
    test_app.include_router(story_characters.story_router, prefix="/api/v1")
    test_app.include_router(story_characters.character_router, prefix="/api/v1")

    # Register exception handlers for proper error handling
    register_exception_handlers(test_app)

    # Override the database dependencies
    async def override_get_db():
        yield db_session

    def override_get_db_session():
        sync_engine = create_engine(
            TEST_DATABASE_URL_SYNC,
            echo=False,
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(sync_engine)
        sync_factory = sessionmaker(
            bind=sync_engine,
            class_=Session,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
        return sync_factory

    def override_get_current_workspace_id():
        return TEST_WORKSPACE_ID

    # NO auth override - let the actual dependency fail with 401

    test_app.dependency_overrides[get_db_session] = override_get_db_session
    test_app.dependency_overrides[get_current_workspace_id] = override_get_current_workspace_id

    with TestClient(test_app) as client:
        yield client

    test_app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def sample_story(db_session):
    """Create a sample story for testing."""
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
    await db_session.commit()
    await db_session.refresh(story)
    
    return story, template


@pytest.fixture
def client(db_session, tmp_path, monkeypatch):
    """Create a test client with authentication."""
    import app.core.config as config_module
    from app.main import create_app
    from app.db.session import get_db
    from app.api.dependencies import get_db_session, get_current_workspace_id, get_current_principal
    from app.services.auth import AuthPrincipal
    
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


class TestCharacterLibraryAPI:
    """Integration tests for workspace character library endpoints."""

    def test_get_workspace_characters_empty(self, client):
        """Test getting characters from empty library."""
        response = client.get(f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "items" in data
        assert isinstance(data["items"], list)
        assert len(data["items"]) == 0
        assert data["total"] == 0

    def test_create_library_character(self, client):
        """Test creating a character in the workspace library."""
        character_data = {
            "workspace_id": TEST_WORKSPACE_ID,
            "name": "Hero",
            "role": "protagonist",
            "description": "The main character",
            "traits": {"brave": True, "age": 25, "hair": "brown"},
            "voice_reference_key": "voice/hero.mp3",
            "visual_reference_key": "images/hero.png",
        }
        
        response = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json=character_data,
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "Hero"
        assert data["role"] == "protagonist"
        assert data["traits"]["brave"] is True
        assert data["traits"]["age"] == 25
        assert data["story_id"] is None  # Library character
        assert "id" in data

    def test_create_library_character_minimal(self, client):
        """Test creating a library character with only required fields."""
        character_data = {
            "workspace_id": TEST_WORKSPACE_ID,
            "name": "Minimal Character",
            "role": "supporting",
        }
        
        response = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json=character_data,
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "Minimal Character"
        assert data["role"] == "supporting"
        assert data["traits"] == {}
        assert data["description"] is None
        assert data["voice_reference_key"] is None
        assert data["visual_reference_key"] is None

    def test_get_workspace_characters(self, client):
        """Test getting characters from workspace library."""
        # Create characters
        for name in ["Hero", "Villain", "Sidekick"]:
            client.post(
                f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
                json={"workspace_id": TEST_WORKSPACE_ID, "name": name, "role": "protagonist" if name == "Hero" else "antagonist"},
            )
        
        response = client.get(f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "items" in data
        assert len(data["items"]) == 3
        names = {c["name"] for c in data["items"]}
        assert names == {"Hero", "Villain", "Sidekick"}

    def test_workspace_isolation(self, client):
        """Test workspace characters are isolated."""
        other_workspace = "00000000-0000-0000-0000-000000000002"
        
        # Create character in workspace 1
        client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Hero", "role": "protagonist"},
        )
        
        # Try to get from workspace 2
        response = client.get(f"/api/v1/workspaces/{other_workspace}/characters")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "items" in data
        assert len(data["items"]) == 0

    def test_get_library_character_by_id(self, client):
        """Test getting a library character by ID."""
        create_resp = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Hero", "role": "protagonist", "traits": {"age": 30}},
        )
        char_id = create_resp.json()["id"]
        
        response = client.get(f"/api/v1/characters/{char_id}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == char_id
        assert data["name"] == "Hero"
        assert data["traits"]["age"] == 30

    def test_update_library_character(self, client):
        """Test updating a library character."""
        create_resp = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Hero", "role": "protagonist", "traits": {"age": 25}},
        )
        char_id = create_resp.json()["id"]
        
        update_data = {
            "name": "Updated Hero",
            "role": "antihero",
            "traits": {"age": 30, "scar": True},
        }
        
        response = client.patch(f"/api/v1/characters/{char_id}", json=update_data)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["name"] == "Updated Hero"
        assert data["role"] == "antihero"
        assert data["traits"]["age"] == 30
        assert data["traits"]["scar"] is True

    def test_update_character_partial(self, client):
        """Test partial update of character."""
        create_resp = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Hero", "role": "protagonist", "traits": {"age": 25, "hair": "brown"}},
        )
        char_id = create_resp.json()["id"]
        
        # Only update role
        response = client.patch(f"/api/v1/characters/{char_id}", json={"role": "antagonist"})
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["name"] == "Hero"  # Unchanged
        assert data["role"] == "antagonist"
        assert data["traits"]["age"] == 25  # Unchanged
        assert data["traits"]["hair"] == "brown"  # Unchanged

    def test_update_character_not_found(self, client):
        """Test updating non-existent character returns 404."""
        fake_id = str(uuid4())
        
        response = client.patch(
            f"/api/v1/characters/{fake_id}",
            json={"name": "New Name"},
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_library_character(self, client):
        """Test deleting a library character."""
        create_resp = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "To Delete", "role": "extra"},
        )
        char_id = create_resp.json()["id"]
        
        response = client.delete(f"/api/v1/characters/{char_id}")
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        
        # Verify deleted
        get_response = client.get(f"/api/v1/characters/{char_id}")
        assert get_response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_library_character_not_found(self, client):
        """Test deleting non-existent character returns 404."""
        fake_id = str(uuid4())
        
        response = client.delete(f"/api/v1/characters/{fake_id}")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_unauthorized_library_access(self, unauthenticated_client):
        """Test library endpoints require authentication."""
        response = unauthenticated_client.get(f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        response = unauthenticated_client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Hero", "role": "protagonist"},
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestStoryCharacterAPI:
    """Integration tests for story-scoped character endpoints."""

    def test_get_story_characters_empty(self, client, sample_story):
        """Test getting characters from story with none."""
        story, _ = sample_story
        
        response = client.get(f"/api/v1/stories/{story.id}/characters")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data["items"], list)
        assert len(data["items"]) == 0

    def test_create_story_character(self, client, sample_story):
        """Test creating a character directly in a story."""
        story, _ = sample_story
        
        character_data = {
            "name": "Story Hero",
            "role": "protagonist",
            "description": "Story-specific hero",
            "traits": {"level": 1},
        }
        
        response = client.post(
            f"/api/v1/stories/{story.id}/characters",
            json=character_data,
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "Story Hero"
        assert data["story_id"] == story.id
        assert data["workspace_id"] == TEST_WORKSPACE_ID

    def test_get_story_characters(self, client, sample_story):
        """Test getting story-scoped characters."""
        story, _ = sample_story
        
        for name in ["Story Hero", "Story Villain"]:
            client.post(
                f"/api/v1/stories/{story.id}/characters",
                json={"name": name, "role": "protagonist" if "Hero" in name else "antagonist"},
            )
        
        response = client.get(f"/api/v1/stories/{story.id}/characters")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["items"]) == 2
        assert all(c["story_id"] == story.id for c in data["items"])

    def test_story_character_isolation(self, client, sample_story):
        """Test story characters are isolated from library and other stories."""
        story, _ = sample_story
        
        # Create library character
        client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"name": "Library Hero", "role": "protagonist"},
        )
        
        # Create story character
        client.post(
            f"/api/v1/stories/{story.id}/characters",
            json={"name": "Story Hero", "role": "protagonist"},
        )
        
        # Get story characters - should only have story one
        response = client.get(f"/api/v1/stories/{story.id}/characters")
        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["name"] == "Story Hero"

    def test_add_library_character_to_story(self, client, sample_story):
        """Test adding a library character to a story."""
        story, _ = sample_story
        
        # Create library character
        lib_resp = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Library Hero", "role": "protagonist", "traits": {"age": 30}},
        )
        lib_char_id = lib_resp.json()["id"]
        
        # Add to story
        add_data = {"character_id": lib_char_id}
        response = client.post(
            f"/api/v1/stories/{story.id}/characters",
            json=add_data,
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "Library Hero"
        assert data["story_id"] == story.id
        assert data["traits"]["age"] == 30
        assert data["id"] != lib_char_id  # Should be a copy, not the same

    def test_add_library_character_to_story_with_overrides(self, client, sample_story):
        """Test adding library character to story with trait overrides."""
        story, _ = sample_story
        
        # Create library character
        lib_resp = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Library Hero", "role": "protagonist", "traits": {"age": 30, "hair": "brown"}},
        )
        lib_char_id = lib_resp.json()["id"]
        
        # Add to story with overrides
        add_data = {
            "character_id": lib_char_id,
            "traits": {"age": 35, "scar": True},  # Override age, add scar
        }
        response = client.post(
            f"/api/v1/stories/{story.id}/characters",
            json=add_data,
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "Library Hero"
        assert data["traits"]["age"] == 35  # Overridden
        assert data["traits"]["hair"] == "brown"  # Preserved from library
        assert data["traits"]["scar"] is True  # Added

    def test_add_library_character_not_found(self, client, sample_story):
        """Test adding non-existent library character returns 404."""
        story, _ = sample_story
        fake_id = str(uuid4())
        
        response = client.post(
            f"/api/v1/stories/{story.id}/characters",
            json={"character_id": fake_id},
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_add_library_character_wrong_workspace(self, client, sample_story, db_session):
        """Test adding library character from different workspace returns 404."""
        story, _ = sample_story
        
        # Create character in different workspace
        other_workspace = "00000000-0000-0000-0000-000000000002"
        # Need to manually create since client only knows TEST_WORKSPACE_ID
        other_char = StoryCharacter(
            id=str(uuid4()),
            workspace_id=other_workspace,
            story_id=None,
            name="Other Workspace Hero",
            role="protagonist",
            traits={},
            metadata={},
        )
        db_session.add(other_char)
        db_session.commit()
        
        response = client.post(
            f"/api/v1/stories/{story.id}/characters",
            json={"character_id": other_char.id},
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_remove_character_from_story(self, client, sample_story):
        """Test removing a character from a story."""
        story, _ = sample_story
        
        # Create story character
        create_resp = client.post(
            f"/api/v1/stories/{story.id}/characters",
            json={"name": "Story Hero", "role": "protagonist"},
        )
        char_id = create_resp.json()["id"]
        
        # Remove from story
        response = client.delete(f"/api/v1/stories/{story.id}/characters/{char_id}")
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        
        # Verify removed from story
        get_response = client.get(f"/api/v1/stories/{story.id}/characters")
        assert len(get_response.json()["items"]) == 0

    def test_remove_character_from_story_not_found(self, client, sample_story):
        """Test removing non-existent character from story returns 404."""
        story, _ = sample_story
        fake_id = str(uuid4())
        
        response = client.delete(f"/api/v1/stories/{story.id}/characters/{fake_id}")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_remove_library_character_from_story_fails(self, client, sample_story):
        """Test trying to remove a library character via story endpoint fails."""
        story, _ = sample_story
        
        # Create library character
        lib_resp = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Library Hero", "role": "protagonist"},
        )
        lib_char_id = lib_resp.json()["id"]
        
        # Try to remove via story endpoint
        response = client.delete(f"/api/v1/stories/{story.id}/characters/{lib_char_id}")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_story_not_found(self, client):
        """Test operations on non-existent story return 404."""
        fake_id = str(uuid4())
        
        response = client.get(f"/api/v1/stories/{fake_id}/characters")
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        response = client.post(
            f"/api/v1/stories/{fake_id}/characters",
            json={"name": "Hero", "role": "protagonist"},
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_unauthorized_story_access(self, unauthenticated_client, sample_story):
        """Test story character endpoints require authentication."""
        story, _ = sample_story
        
        response = unauthenticated_client.get(f"/api/v1/stories/{story.id}/characters")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        response = unauthenticated_client.post(
            f"/api/v1/stories/{story.id}/characters",
            json={"name": "Hero", "role": "protagonist"},
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestCharacterTraitsAPI:
    """Integration tests for character trait editing."""

    def test_complex_traits_json(self, client):
        """Test character with complex nested traits."""
        complex_traits = {
            "physical": {"height": 180, "weight": 75, "eye_color": "blue"},
            "personality": ["brave", "impulsive", "loyal"],
            "skills": {"combat": 9, "diplomacy": 3, "stealth": 7},
            "backstory": "Born in a small village...",
            "stats": {"strength": 18, "intelligence": 12},
        }
        
        response = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Complex Hero", "role": "protagonist", "traits": complex_traits},
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["traits"]["physical"]["height"] == 180
        assert data["traits"]["personality"][0] == "brave"
        assert data["traits"]["skills"]["combat"] == 9

    def test_update_traits_merges(self, client):
        """Test updating traits replaces the entire object."""
        create_resp = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Hero", "role": "protagonist", "traits": {"age": 25, "hair": "brown"}},
        )
        char_id = create_resp.json()["id"]
        
        # Update with completely different traits
        response = client.patch(
            f"/api/v1/characters/{char_id}",
            json={"traits": {"age": 30, "scar": True, "weapon": "sword"}},
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["traits"]["age"] == 30
        assert data["traits"]["scar"] is True
        assert data["traits"]["weapon"] == "sword"
        # Old traits should be gone
        assert "hair" not in data["traits"]

    def test_empty_traits(self, client):
        """Test character with empty traits."""
        response = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Hero", "role": "protagonist", "traits": {}},
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["traits"] == {}

    def test_null_traits_defaults_to_empty(self, client):
        """Test character without traits defaults to empty object."""
        response = client.post(
            f"/api/v1/workspaces/{TEST_WORKSPACE_ID}/characters",
            json={"workspace_id": TEST_WORKSPACE_ID, "name": "Hero", "role": "protagonist"},
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["traits"] == {}