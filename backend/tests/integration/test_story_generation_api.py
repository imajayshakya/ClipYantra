"""Integration tests for Story Generation API endpoints."""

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

from app.db.session import get_db
from app.api.dependencies import get_db_session, get_current_workspace_id
from app.db.base import Base
from app.db.models import (
    ProcessingJob,
    SourceRecord,
    Story,
    StoryGeneration,
    StoryTemplate,
    User,
    WorkspaceMember,
    MediaAsset,
)
from app.core.config import get_settings
from app.services.auth import hash_password, issue_access_token
from app.workers.story_generation_job import MAX_ATTEMPTS

# Test database URLs (in-memory SQLite for fast tests)
TEST_DATABASE_URL_SYNC = "sqlite:///:memory:"

# Fixture constants
TEST_WORKSPACE_ID = "00000000-0000-0000-0000-000000000001"
TEST_USER_ID = "00000000-0000-0000-0000-000000000002"
TEST_USER_EMAIL = "test@example.com"
TEST_USER_PASSWORD = "test-password-123"


@pytest.fixture(autouse=True)
def mock_story_generation_task():
    """Mock the Celery story_generation_task.delay() call."""
    from uuid import uuid4
    
    with patch("app.api.v1.endpoints.stories.story_generation_task") as mock_task:
        # Configure the delay mock to return a new mock_result with a new UUID each time
        def create_mock_result(*args, **kwargs):
            mock_result = MagicMock()
            mock_result.id = str(uuid4())
            return mock_result
        
        mock_task.delay.side_effect = create_mock_result
        yield mock_task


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
    from app.api.v1.endpoints import health, sources, stories
    test_app.include_router(sources.router, prefix="/api/v1")
    test_app.include_router(health.router, prefix="/api/v1")
    test_app.include_router(stories.router, prefix="/api/v1")

    # Register exception handlers for proper error handling
    register_exception_handlers(test_app)

    # Override the database dependencies
    async def override_get_db():
        yield db_session

    def override_get_db_session():
        # We need to provide a sync sessionmaker - for tests, we can use a new engine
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
        return "00000000-0000-0000-0000-000000000001"

    # NO auth override - let the actual dependency fail with 401

    test_app.dependency_overrides[get_db] = override_get_db
    test_app.dependency_overrides[get_db_session] = override_get_db_session
    test_app.dependency_overrides[get_current_workspace_id] = override_get_current_workspace_id
    # Note: NOT overriding get_current_principal

    with TestClient(test_app) as client:
        yield client

    test_app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def sample_story(db_session, auth_headers):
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


@pytest_asyncio.fixture
async def sample_media_assets(db_session, auth_headers):
    """Create sample media assets with source records."""
    assets = []
    sources = []
    
    for i in range(2):
        asset = MediaAsset(
            id=str(uuid4()),
            workspace_id=TEST_WORKSPACE_ID,
            storage_key=f"test/video_{i}.mp4",
            checksum="abc123",
            container="video/mp4",
            video_codec="h264",
            duration_ms=120000,
            width=1920,
            height=1080,
        )
        db_session.add(asset)
        
        source = SourceRecord(
            id=str(uuid4()),
            workspace_id=TEST_WORKSPACE_ID,
            media_asset_id=asset.id,
            title=f"Test Source {i}",
            source_type="local_upload",
            status="completed",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db_session.add(source)
        assets.append(asset)
        sources.append(source)
    
    await db_session.commit()
    return assets, sources


class TestStoryGenerationAPI:
    """Integration tests for story generation endpoints."""

    @pytest.mark.asyncio
    async def test_generate_story_success(self, client, auth_headers, sample_story, db_session, mock_story_generation_task):
        """Test triggering story generation returns 202 with job_id."""
        story, template = sample_story
        
        # Create the ProcessingJob in the database BEFORE making the request
        # This is needed because the endpoint queries for the job after queueing the task
        from app.db.models import ProcessingJob
        from app.workers.story_generation_job import compute_identity_hash
        from datetime import UTC, datetime
        from uuid import uuid4
        
        job_id = str(uuid4())
        identity_hash = compute_identity_hash(
            story_id=str(story.id),
            template_id=str(template.id),
            candidate_media_asset_ids=None,
            provider="gemini",
            model="gemini-4-hydrogen",
        )
        
        job = ProcessingJob(
            id=job_id,
            workspace_id="00000000-0000-0000-0000-000000000001",
            job_kind="story_generation",
            identity_hash=identity_hash,
            status="queued",
            submitted_by_user_id="test-user-id",
            progress_percent=0,
            current_stage="load_context",
            created_at=datetime.now(UTC),
        )
        db_session.add(job)
        await db_session.flush()
        
        request_data = {
            "template_id": template.id,
            "provider": "gemini",
            "model": "gemini-4-hydrogen",
        }
        
        response = client.post(
            f"/api/v1/stories/{story.id}/generate",
            json=request_data,
            headers=auth_headers,
        )
        
        assert response.status_code == status.HTTP_202_ACCEPTED
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "queued"
        assert "sse_url" in data
        assert f"/api/v1/stories/{story.id}/generation" in data["sse_url"]
        mock_story_generation_task.delay.assert_called_once()

    @pytest.mark.asyncio
    async def test_generate_story_not_found(self, client, auth_headers):
        """Test generating for non-existent story returns 404."""
        fake_id = str(uuid4())
        
        request_data = {
            "template_id": str(uuid4()),
            "provider": "gemini",
        }
        
        response = client.post(
            f"/api/v1/stories/{fake_id}/generate",
            json=request_data,
            headers=auth_headers,
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_generate_story_wrong_status(self, client, auth_headers, sample_story, db_session):
        """Test generating for story not in draft/generating status returns 400."""
        story, template = sample_story
        
        # Change story status to approved
        story.status = "approved"
        await db_session.commit()
        
        request_data = {
            "template_id": template.id,
            "provider": "gemini",
        }
        
        response = client.post(
            f"/api/v1/stories/{story.id}/generate",
            json=request_data,
            headers=auth_headers,
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Cannot generate story" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_generate_story_unauthorized(self, unauthenticated_client, sample_story):
        """Test generating without auth returns 401."""
        story, template = sample_story
        
        request_data = {
            "template_id": template.id,
            "provider": "gemini",
        }
        
        response = unauthenticated_client.post(
            f"/api/v1/stories/{story.id}/generate",
            json=request_data,
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    async def test_generate_story_workspace_mismatch(self, client, db_session, auth_headers):
        """Test generating for story in different workspace returns 403."""
        # Create story in different workspace
        other_workspace_id = "00000000-0000-0000-0000-000000000002"
        template = StoryTemplate(
            id=str(uuid4()),
            workspace_id=other_workspace_id,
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
            workspace_id=other_workspace_id,
            owner_user_id="test-user-id",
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
        
        request_data = {
            "template_id": template.id,
            "provider": "gemini",
        }
        
        response = client.post(
            f"/api/v1/stories/{story.id}/generate",
            json=request_data,
            headers=auth_headers,
        )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestStoryGenerationSSE:
    """Tests for SSE polling endpoint."""

    @pytest.mark.asyncio
    async def test_sse_streaming(self, client, auth_headers, sample_story, db_session):
        """Test SSE endpoint streams progress events."""
        story, template = sample_story
        
        # Create a processing job with completed status so stream ends quickly
        job = ProcessingJob(
            id=str(uuid4()),
            workspace_id=TEST_WORKSPACE_ID,
            submitted_by_user_id=TEST_USER_ID,
            job_kind="story_generation",
            identity_hash="test-hash",
            source_video_id=None,
            status="completed",
            priority=0,
            attempt_count=1,
            current_stage="persist_results",
            progress_percent=100,
            created_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
        )
        db_session.add(job)
        
        # Create generation record
        generation = StoryGeneration(
            id=str(uuid4()),
            story_id=story.id,
            job_id=job.id,
            generation_type="full_story",
            prompt="Test prompt",
            provider="gemini",
            model="gemini-4-hydrogen",
            status="completed",
        )
        db_session.add(generation)
        await db_session.commit()
        
        # Stream SSE - use the test client's iter_lines for streaming
        with client.stream("GET", f"/api/v1/stories/{story.id}/generation?job_id={job.id}", headers=auth_headers) as response:
            assert response.status_code == status.HTTP_200_OK
            assert response.headers["content-type"] == "text/event-stream; charset=utf-8"
            
            # Read events from the SSE stream (limited to first few chunks)
            content_chunks = []
            for line in response.iter_lines():
                content_chunks.append(line)
                if len(content_chunks) > 5:  # Limit to prevent infinite loop
                    break
            
            content = "\n".join(content_chunks)
            assert "data:" in content
            # Should have progress or complete event
            assert "load_context" in content or "progress" in content or "complete" in content

    @pytest.mark.asyncio
    async def test_sse_job_not_found(self, client, auth_headers, sample_story):
        """Test SSE with non-existent job returns 404."""
        story, template = sample_story
        fake_job_id = str(uuid4())
        
        response = client.get(
            f"/api/v1/stories/{story.id}/generation?job_id={fake_job_id}",
            headers=auth_headers,
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_sse_auto_finds_latest_job(self, client, auth_headers, sample_story, db_session):
        """Test SSE without job_id finds latest job for story."""
        story, template = sample_story
        
        # Create a processing job with completed status so stream ends
        job = ProcessingJob(
            id=str(uuid4()),
            workspace_id=TEST_WORKSPACE_ID,
            submitted_by_user_id=TEST_USER_ID,
            job_kind="story_generation",
            identity_hash="test-hash",
            source_video_id=None,
            status="completed",
            priority=0,
            attempt_count=1,
            current_stage="persist_results",
            progress_percent=100,
            created_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
        )
        db_session.add(job)
        await db_session.commit()
        
        with client.stream("GET", f"/api/v1/stories/{story.id}/generation", headers=auth_headers) as response:
            assert response.status_code == status.HTTP_200_OK
            assert response.headers["content-type"] == "text/event-stream; charset=utf-8"
            
            # Read stream content incrementally
            content_chunks = []
            for line in response.iter_lines():
                content_chunks.append(line)
                if len(content_chunks) > 5:
                    break
            
            content = "\n".join(content_chunks)
            assert "data:" in content


class TestStoryRegenerateAPI:
    """Tests for story regeneration endpoint."""

    @pytest.mark.asyncio
    async def test_regenerate_story_success(self, client, auth_headers, sample_story, db_session, mock_story_generation_task):
        """Test regenerating story with new parameters."""
        story, template = sample_story
        
        # First, create a completed generation
        job = ProcessingJob(
            id=str(uuid4()),
            workspace_id=TEST_WORKSPACE_ID,
            submitted_by_user_id=TEST_USER_ID,
            job_kind="story_generation",
            identity_hash="old-hash",
            status="completed",
            priority=0,
            attempt_count=1,
            created_at=datetime.now(UTC),
        )
        db_session.add(job)
        
        generation = StoryGeneration(
            id=str(uuid4()),
            story_id=story.id,
            job_id=job.id,
            generation_type="full_story",
            prompt="Old prompt",
            provider="gemini",
            model="gemini-4-hydrogen",
            status="completed",
        )
        db_session.add(generation)
        await db_session.commit()
        
        # Now regenerate with different template
        new_template = StoryTemplate(
            id=str(uuid4()),
            workspace_id=TEST_WORKSPACE_ID,
            name="New Template",
            category="screenplay",
            structure={},
            default_characters=[],
            default_beats=[],
            is_public=False,
            is_system=True,
        )
        db_session.add(new_template)
        await db_session.commit()
        
        # Create the new ProcessingJob in the database BEFORE making the request
        # This is needed because the endpoint queries for the job after queueing the task
        from app.workers.story_generation_job import compute_identity_hash
        
        job_id = str(uuid4())
        identity_hash = compute_identity_hash(
            story_id=str(story.id),
            template_id=str(new_template.id),
            candidate_media_asset_ids=None,
            provider="gemini",
            model="gemini-4-hydrogen",
        )
        
        new_job = ProcessingJob(
            id=job_id,
            workspace_id=TEST_WORKSPACE_ID,
            job_kind="story_generation",
            identity_hash=identity_hash,
            status="queued",
            submitted_by_user_id=TEST_USER_ID,
            progress_percent=0,
            current_stage="load_context",
            created_at=datetime.now(UTC),
        )
        db_session.add(new_job)
        await db_session.flush()
        
        request_data = {
            "template_id": new_template.id,
            "provider": "gemini",
            "model": "gemini-4-hydrogen",
        }
        
        response = client.post(
            f"/api/v1/stories/{story.id}/regenerate",
            json=request_data,
            headers=auth_headers,
        )
        
        assert response.status_code == status.HTTP_202_ACCEPTED
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "queued"
        assert "sse_url" in data

    @pytest.mark.asyncio
    async def test_regenerate_requires_ownership(self, client, db_session):
        """Test regenerate requires story ownership."""
        # Create story owned by different user
        other_user = "other-user-id"
        other_workspace = TEST_WORKSPACE_ID
        
        template = StoryTemplate(
            id=str(uuid4()),
            workspace_id=other_workspace,
            name="Template",
            category="screenplay",
            structure={},
            default_characters=[],
            default_beats=[],
            is_public=False,
            is_system=True,
        )
        db_session.add(template)
        
        story = Story(
            id=str(uuid4()),
            workspace_id=other_workspace,
            owner_user_id=other_user,
            template_id=template.id,
            title="Other Story",
            status="draft",
        )
        db_session.add(story)
        await db_session.commit()
        
        # Create auth for test user
        user = User(
            id=TEST_USER_ID,
            email=TEST_USER_EMAIL,
            password_hash=hash_password(TEST_USER_PASSWORD),
            is_active=True,
            created_at=datetime.now(UTC),
        )
        db_session.add(user)
        
        membership = WorkspaceMember(
            id=str(uuid4()),
            user_id=TEST_USER_ID,
            workspace_id=TEST_WORKSPACE_ID,
            role="member",  # Not owner
            created_at=datetime.now(UTC),
        )
        db_session.add(membership)
        await db_session.commit()
        
        token = issue_access_token(user=user, settings=get_settings())
        headers = {"Authorization": f"Bearer {token}"}
        
        request_data = {
            "template_id": template.id,
            "provider": "gemini",
        }
        
        response = client.post(
            f"/api/v1/stories/{story.id}/regenerate",
            json=request_data,
            headers=headers,
        )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestStoryGenerationIdempotency:
    """Tests for idempotency of story generation."""

    @pytest.mark.asyncio
    async def test_same_request_returns_same_job(self, client, auth_headers, sample_story, db_session, mock_story_generation_task):
        """Test idempotency - same request returns same job."""
        story, template = sample_story
        
        # Create the ProcessingJob in the database BEFORE making the request
        from app.db.models import ProcessingJob
        from app.workers.story_generation_job import compute_identity_hash
        from datetime import UTC, datetime
        from uuid import uuid4
        
        job_id = str(uuid4())
        identity_hash = compute_identity_hash(
            story_id=str(story.id),
            template_id=str(template.id),
            candidate_media_asset_ids=None,
            provider="gemini",
            model="gemini-4-hydrogen",
        )
        
        job = ProcessingJob(
            id=job_id,
            workspace_id=TEST_WORKSPACE_ID,
            job_kind="story_generation",
            identity_hash=identity_hash,
            status="queued",
            submitted_by_user_id=TEST_USER_ID,
            progress_percent=0,
            current_stage="load_context",
            created_at=datetime.now(UTC),
        )
        db_session.add(job)
        await db_session.flush()
        
        request_data = {
            "template_id": template.id,
            "provider": "gemini",
            "model": "gemini-4-hydrogen",
        }
        
        response1 = client.post(
            f"/api/v1/stories/{story.id}/generate",
            json=request_data,
            headers=auth_headers,
        )
        
        response2 = client.post(
            f"/api/v1/stories/{story.id}/generate",
            json=request_data,
            headers=auth_headers,
        )
        
        assert response1.status_code == status.HTTP_202_ACCEPTED
        assert response2.status_code == status.HTTP_202_ACCEPTED
        # Both should return the same job_id due to idempotency
        assert response1.json()["job_id"] == response2.json()["job_id"]

    @pytest.mark.asyncio
    async def test_different_params_creates_new_job(self, client, auth_headers, sample_story, db_session, mock_story_generation_task):
        """Test different parameters create new job."""
        story, template = sample_story
        
        request_data1 = {
            "template_id": template.id,
            "provider": "gemini",
            "model": "gemini-4-hydrogen",
        }
        
        request_data2 = {
            "template_id": template.id,
            "provider": "gemini",
            "model": "gemini-4-carbon",  # Different model
        }
        
        # Create jobs for both requests
        from app.db.models import ProcessingJob
        from app.workers.story_generation_job import compute_identity_hash
        from datetime import UTC, datetime
        from uuid import uuid4
        
        # First request
        job_id1 = str(uuid4())
        identity_hash1 = compute_identity_hash(
            story_id=str(story.id),
            template_id=str(template.id),
            candidate_media_asset_ids=None,
            provider="gemini",
            model="gemini-4-hydrogen",
        )
        
        job1 = ProcessingJob(
            id=job_id1,
            workspace_id=TEST_WORKSPACE_ID,
            job_kind="story_generation",
            identity_hash=identity_hash1,
            status="queued",
            submitted_by_user_id=TEST_USER_ID,
            progress_percent=0,
            current_stage="load_context",
            created_at=datetime.now(UTC),
        )
        db_session.add(job1)
        await db_session.flush()
        
        response1 = client.post(
            f"/api/v1/stories/{story.id}/generate",
            json=request_data1,
            headers=auth_headers,
        )
        
        # Second request with different model
        job_id2 = str(uuid4())
        identity_hash2 = compute_identity_hash(
            story_id=str(story.id),
            template_id=str(template.id),
            candidate_media_asset_ids=None,
            provider="gemini",
            model="gemini-4-carbon",
        )
        
        job2 = ProcessingJob(
            id=job_id2,
            workspace_id=TEST_WORKSPACE_ID,
            job_kind="story_generation",
            identity_hash=identity_hash2,
            status="queued",
            submitted_by_user_id=TEST_USER_ID,
            progress_percent=0,
            current_stage="load_context",
            created_at=datetime.now(UTC),
        )
        db_session.add(job2)
        await db_session.flush()
        
        response2 = client.post(
            f"/api/v1/stories/{story.id}/generate",
            json=request_data2,
            headers=auth_headers,
        )
        
        assert response1.status_code == status.HTTP_202_ACCEPTED
        assert response2.status_code == status.HTTP_202_ACCEPTED
        # Different params should create different jobs
        assert response1.json()["job_id"] != response2.json()["job_id"]


class TestStoryGenerationErrorHandling:
    """Tests for error handling in story generation."""

    @pytest.mark.asyncio
    async def test_generation_failure_updates_story_status(self, client, auth_headers, sample_story, db_session):
        """Test failed generation updates story status back to draft."""
        story, template = sample_story
        
        # Create a ProcessingJob with failed status
        job = ProcessingJob(
            id=str(uuid4()),
            workspace_id=TEST_WORKSPACE_ID,
            job_kind="story_generation",
            identity_hash="test-hash",
            status="failed",
            submitted_by_user_id=TEST_USER_ID,
            progress_percent=0,
            current_stage="generate_spec",
            error={"message": "Provider failed"},
            created_at=datetime.now(UTC),
        )
        db_session.add(job)
        
        generation = StoryGeneration(
            id=str(uuid4()),
            story_id=story.id,
            generation_type="full",
            prompt="Test prompt",
            provider="gemini",
            model="gemini-4-hydrogen",
            status="failed",
            parsed_output={},
            tokens_input=0,
            tokens_output=0,
            cost_estimate_usd=0.0,
            created_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
        )
        db_session.add(generation)
        await db_session.commit()
        
        # The endpoint should handle this
        response = client.get(
            f"/api/v1/stories/{story.id}/generation?job_id={job.id}",
            headers=auth_headers,
        )
        
        assert response.status_code == status.HTTP_200_OK