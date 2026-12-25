"""Integration tests for Transcription fallback API endpoints (TRN-002)."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.db.models import MediaAsset, SourceRecord, Transcript, Workspace, WorkspaceMember, SourceRights, User
from app.api.dependencies import get_current_principal, get_current_workspace_id, get_db_session
from app.db.session import get_db
from app.main import create_app


@pytest.fixture
def sessions(tmp_path):
    """Create a sessionmaker using SQLite file database for integration tests."""
    engine = create_engine(
        f"sqlite:///{tmp_path / 'trn002.db'}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # Create all tables directly from model metadata (Alembic migrations
    # hit SQLite ALTER-constraint limitations on pre-existing migrations;
    # TRN-002 tables are included via model metadata).
    from app.db.base import Base
    Base.metadata.create_all(engine)

    SessionFactory = sessionmaker(engine, expire_on_commit=False)
    yield SessionFactory
    engine.dispose()


@pytest.fixture
def media_asset_id(sessions):
    """Create a test media asset with proper ownership and rights."""
    with sessions.begin() as db:
        db.add(User(id="test-user-id", email="test@example.com", password_hash="hash", is_active=True))
        db.add(Workspace(id="test_workspace", name="Test Workspace"))
        db.flush()
        db.add(WorkspaceMember(id=str(uuid4()), user_id="test-user-id", workspace_id="test_workspace", role="owner"))
        source = SourceRecord(id=str(uuid4()), workspace_id="test_workspace", title="test_video.mp4", source_type="upload", status="completed", checksum="abc123")
        db.add(source)
        db.flush()
        db.add(SourceRights(source_id=source.id, rights_declaration="owned"))
        media = MediaAsset(
            id=str(uuid4()),
            source_id=source.id,
            workspace_id="test_workspace",
            storage_key="videos/test_video.mp4",
            checksum="abc123",
            container="videos",
            video_codec="h264",
            audio_codec="aac",
            duration_ms=20000,
            width=1920,
            height=1080,
            validation_status="ready",
            asset_role="original",
        )
        db.add(media)
        db.flush()
        media_id = media.id
    return media_id


def override_dependencies(mock_session, mock_sync_session_factory, mock_sync_session, mock_principal):
    """Return dependency overrides for the test app."""
    return {
        get_db: lambda: mock_session,
        get_db_session: lambda: mock_sync_session_factory,
        get_current_workspace_id: lambda: "test_workspace",
        get_current_principal: lambda: mock_principal,
    }


class TestTranscriptionFallbackAPI:
    """Test fallback policy and history API endpoints."""

    @pytest.fixture
    def app(self):
        return create_app()

    @pytest.fixture
    def mock_session(self):
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def mock_sync_session_factory(self):
        factory = MagicMock(spec=sessionmaker)
        return factory

    @pytest.fixture
    def mock_sync_session(self):
        session = MagicMock(spec=Session)
        return session

    @pytest.fixture
    def mock_principal(self):
        principal = MagicMock()
        principal.user_id = "test-user-id"
        return principal

    @pytest.fixture
    def client(self, app, mock_session, mock_sync_session_factory, mock_sync_session, mock_principal):
        app.dependency_overrides = override_dependencies(
            mock_session, mock_sync_session_factory, mock_sync_session, mock_principal
        )
        mock_sync_session_factory.return_value.__enter__.return_value = mock_sync_session
        client = TestClient(app)
        yield client
        app.dependency_overrides.clear()

    def test_get_fallback_policy_returns_default_when_none(self, client, mock_session, mock_sync_session, media_asset_id):
        """GET /{media_asset_id}/transcription-fallback-policy returns default policy when none configured."""
        mock_session.get.return_value = MediaAsset(id=media_asset_id, workspace_id="test_workspace")

        # Mock repo returns None
        with patch("app.repositories.transcription_repository.TranscriptionRepository.get_fallback_policy", return_value=None):
            response = client.get(f"/api/v1/media-assets/{media_asset_id}/transcription-fallback-policy")

        assert response.status_code == 200
        data = response.json()
        assert data["workspace_id"] == "test_workspace"
        assert data["enabled"] is True
        assert "whisperx" in data["provider_chain"]

    def test_get_fallback_policy_returns_configured(self, client, mock_session, mock_sync_session, media_asset_id):
        """GET returns configured policy when one exists."""
        mock_session.get.return_value = MediaAsset(id=media_asset_id, workspace_id="test_workspace")

        from app.db.models import FallbackPolicy
        policy = FallbackPolicy(
            id="policy-1",
            workspace_id="test_workspace",
            enabled=True,
            provider_chain=["deepgram", "whisperx"],
            max_attempts=2,
            retry_delay_ms=500,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        with patch("app.repositories.transcription_repository.TranscriptionRepository.get_fallback_policy", return_value=policy):
            response = client.get(f"/api/v1/media-assets/{media_asset_id}/transcription-fallback-policy")

        assert response.status_code == 200
        data = response.json()
        assert data["provider_chain"] == ["deepgram", "whisperx"]
        assert data["max_attempts"] == 2

    def test_patch_fallback_policy_updates(self, client, mock_session, mock_sync_session, media_asset_id):
        """PATCH /{media_asset_id}/transcription-fallback-policy updates the policy."""
        mock_session.get.return_value = MediaAsset(id=media_asset_id, workspace_id="test_workspace")

        updated_policy = MagicMock()
        updated_policy.id = "policy-1"
        updated_policy.workspace_id = "test_workspace"
        updated_policy.enabled = False
        updated_policy.provider_chain = ["deepgram"]
        updated_policy.max_attempts = 1
        updated_policy.retry_delay_ms = 2000
        updated_policy.created_at = datetime.now(UTC)
        updated_policy.updated_at = datetime.now(UTC)

        with patch("app.repositories.transcription_repository.TranscriptionRepository.upsert_fallback_policy", return_value=updated_policy):
            response = client.patch(
                f"/api/v1/media-assets/{media_asset_id}/transcription-fallback-policy",
                json={"enabled": False, "provider_chain": ["deepgram"], "max_attempts": 1, "retry_delay_ms": 2000},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["enabled"] is False
        assert data["provider_chain"] == ["deepgram"]

    def test_get_fallback_history(self, client, mock_session, mock_sync_session, media_asset_id):
        """GET /transcripts/{transcript_id}/fallback-history returns history entries."""
        transcript_id = str(uuid4())
        async def fake_get(model, ident, *args, **kwargs):
            if model == MediaAsset:
                ma = MagicMock()
                ma.id = media_asset_id
                ma.workspace_id = "test_workspace"
                return ma
            if model == Transcript:
                return MagicMock(id=transcript_id, media_asset_id=str(media_asset_id))
            return None
        mock_session.get = AsyncMock(side_effect=fake_get)

        from app.db.models import FallbackHistory
        history_items = [
            FallbackHistory(
                id="h1",
                transcript_id=transcript_id,
                attempt_index=0,
                provider="whisperx",
                error_code="PROVIDER_ERROR",
                timestamp=datetime.now(UTC),
                outcome="failed",
                error_message="timeout",
            ),
            FallbackHistory(
                id="h2",
                transcript_id=transcript_id,
                attempt_index=1,
                provider="deepgram",
                error_code=None,
                timestamp=datetime.now(UTC),
                outcome="succeeded",
                error_message=None,
            ),
        ]
        with patch("app.repositories.transcription_repository.TranscriptionRepository.get_fallback_history", return_value=history_items), \
             patch("app.repositories.transcription_repository.TranscriptionRepository.count_fallback_history", return_value=2):
            response = client.get(f"/api/v1/media-assets/{media_asset_id}/transcripts/{transcript_id}/fallback-history")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2
        assert data["items"][0]["provider"] == "whisperx"
        assert data["items"][0]["outcome"] == "failed"
        assert data["items"][1]["provider"] == "deepgram"
        assert data["items"][1]["outcome"] == "succeeded"

    def test_get_fallback_history_transcript_not_found(self, client, mock_session, mock_sync_session, media_asset_id):
        """GET fallback history returns 404 when transcript missing."""
        async def fake_get(model, ident, *args, **kwargs):
            if model == MediaAsset:
                ma = MagicMock()
                ma.id = media_asset_id
                ma.workspace_id = "test_workspace"
                return ma
            if model == Transcript:
                return None
            return None
        mock_session.get = AsyncMock(side_effect=fake_get)

        response = client.get(f"/api/v1/media-assets/{media_asset_id}/transcripts/{uuid4()}/fallback-history")

        assert response.status_code == 404

    def test_get_fallback_policy_media_asset_not_found(self, client, mock_session, mock_sync_session, media_asset_id):
        """GET fallback policy returns 404 when media asset missing."""
        mock_session.get.return_value = None

        response = client.get(f"/api/v1/media-assets/{media_asset_id}/transcription-fallback-policy")

        assert response.status_code == 404
