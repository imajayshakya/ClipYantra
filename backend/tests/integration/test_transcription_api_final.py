"""Integration tests for Transcription API endpoints (ING-003)."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock, patch, MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import sessionmaker, Session

from app.db.models import MediaAsset, SourceRecord, Transcript, TranscriptSegment
from app.api.dependencies import get_current_principal, get_current_workspace_id, get_db_session
from app.db.session import get_db
from app.main import create_app


class TestTranscriptionAPI:
    """Test transcription API endpoints."""

    @pytest.fixture
    def app(self):
        """Create test app."""
        return create_app()

    @pytest.fixture
    def mock_session(self):
        """Create mock async database session."""
        session = AsyncMock(spec=AsyncSession)
        return session

    @pytest.fixture
    def mock_sync_session_factory(self):
        """Create mock sync session factory."""
        factory = MagicMock(spec=sessionmaker)
        return factory

    @pytest.fixture
    def mock_sync_session(self):
        """Create mock sync session."""
        session = MagicMock(spec=Session)
        return session

    @pytest.fixture
    def mock_principal(self):
        """Create mock auth principal."""
        principal = Mock()
        principal.user_id = "test-user-id"
        return principal

    @pytest.fixture
    def client(self, app, mock_session, mock_sync_session_factory, mock_sync_session, mock_principal):
        """Create test client with overridden DB dependencies."""
        app.dependency_overrides[get_db] = lambda: mock_session
        app.dependency_overrides[get_db_session] = lambda: mock_sync_session_factory
        app.dependency_overrides[get_current_workspace_id] = lambda: "test_workspace"
        app.dependency_overrides[get_current_principal] = lambda: mock_principal
        mock_sync_session_factory.return_value.__enter__.return_value = mock_sync_session
        
        client = TestClient(app)
        yield client
        app.dependency_overrides.clear()

    @pytest.fixture
    def sample_media_asset(self):
        """Create sample MediaAsset."""
        source_id = str(uuid4())
        return MediaAsset(
            id=str(uuid4()),
            source_id=source_id,
            workspace_id="test_workspace",
            storage_key="videos/test_video.mp4",
            checksum="abc123",
            container="videos",
            video_codec="h264",
            audio_codec="aac",
            duration_ms=2700000,
            width=1920,
            height=1080,
            validation_status="ready",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

    @pytest.fixture
    def sample_source_record(self, sample_media_asset):
        """Create sample SourceRecord."""
        return SourceRecord(
            id=sample_media_asset.source_id,
            title="Test Video",
            source_type="upload",
            status="ready",
            workspace_id="test_workspace",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

    @pytest.fixture
    def sample_transcript(self, sample_media_asset):
        """Create sample Transcript."""
        return Transcript(
            id=str(uuid4()),
            source_id=sample_media_asset.source_id,
            media_asset_id=sample_media_asset.id,
            workspace_id=sample_media_asset.workspace_id,
            provider="whisperx",
            model="large-v3",
            language="en",
            full_text="Hello world. This is a test transcript.",
            status="completed",
            version=1,
            validation_error=None,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

    @pytest.fixture
    def sample_segments(self, sample_transcript):
        """Create sample TranscriptSegments."""
        return [
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=sample_transcript.id,
                start_ms=0,
                end_ms=10000,
                text="Hello world.",
                confidence=0.95,
                speaker="SPEAKER_00",
                word_alignments=[],
                created_at=datetime.now(UTC),
            ),
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=sample_transcript.id,
                start_ms=10000,
                end_ms=20000,
                text="This is a test transcript.",
                confidence=0.92,
                speaker="SPEAKER_01",
                word_alignments=[],
                created_at=datetime.now(UTC),
            ),
        ]

    @patch("app.db.job_repository.JobRepository.reserve_transcription")
    def test_start_transcription_success(
        self, mock_reserve, client, mock_sync_session, sample_media_asset, sample_source_record
    ):
        """Test starting transcription successfully."""
        mock_reserve.return_value = ("test-job-id", "test-identity-hash")
        mock_sync_session.get.side_effect = [sample_media_asset, sample_source_record]

        response = client.post(
            f"/api/v1/media-assets/{sample_media_asset.id}/transcribe",
            json={
                "provider_hint": "whisperx",
                "language": "en",
                "diarization": True,
                "word_alignments": True,
            },
        )

        assert response.status_code == 202
        data = response.json()
        assert data["media_asset_id"] == sample_media_asset.id
        assert data["job_id"] == "test-job-id"
        assert data["status"] == "queued"
        assert data["progress_percent"] == 0

        mock_reserve.assert_called_once()

    @patch("app.db.job_repository.JobRepository.reserve_transcription")
    def test_start_transcription_media_asset_not_found(self, mock_reserve, client, mock_sync_session):
        """Test starting transcription for non-existent media asset."""
        mock_reserve.side_effect = ValueError("MediaAsset not found")

        response = client.post(
            f"/api/v1/media-assets/{uuid4()}/transcribe",
            json={"language": "en"},
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @patch("app.db.job_repository.JobRepository.reserve_transcription")
    def test_start_transcription_source_record_not_found(
        self, mock_reserve, client, mock_sync_session, sample_media_asset
    ):
        """Test starting transcription when source record missing."""
        mock_reserve.side_effect = ValueError("SourceRecord not found")

        response = client.post(
            f"/api/v1/media-assets/{sample_media_asset.id}/transcribe",
            json={"language": "en"},
        )

        assert response.status_code == 404
        assert "sourcerecord" in response.json()["detail"].lower()

    @patch("app.db.job_repository.JobRepository.reserve_transcription")
    def test_start_transcription_already_transcribed(
        self, mock_reserve, client, mock_sync_session, sample_media_asset, sample_source_record, sample_transcript
    ):
        """Test starting transcription when already transcribed (idempotent - returns existing job)."""
        mock_reserve.return_value = ("test-job-id", "test-identity-hash")
        sample_source_record.status = "transcribed"
        mock_sync_session.get.side_effect = [sample_media_asset, sample_source_record]

        response = client.post(
            f"/api/v1/media-assets/{sample_media_asset.id}/transcribe",
            json={"language": "en"},
        )

        # Note: The new implementation doesn't check existing transcripts in the endpoint
        # It relies on the job repository's idempotency
        assert response.status_code == 202

    def test_get_transcription_status(self, client, mock_session, sample_media_asset, sample_source_record, sample_transcript, sample_segments):
        """Test getting transcription status."""
        sample_source_record.status = "transcribed"
        mock_session.get.side_effect = [sample_media_asset, sample_source_record]

        mock_result = Mock()
        mock_result.scalars.return_value.first.return_value = sample_transcript

        segments_result = Mock()
        segments_result.scalars.return_value.all.return_value = sample_segments

        mock_session.execute.side_effect = [mock_result, segments_result]

        response = client.get(f"/api/v1/media-assets/{sample_media_asset.id}/transcription")

        assert response.status_code == 200
        data = response.json()
        assert data["transcript_id"] == sample_transcript.id
        assert data["media_asset_id"] == sample_media_asset.id
        assert data["provider"] == "whisperx"
        assert data["language"] == "en"
        assert data["source_status"] == "transcribed"

    def test_get_transcription_status_not_found(self, client, mock_session, sample_media_asset):
        """Test getting transcription status when no transcript exists."""
        mock_session.get.return_value = None

        response = client.get(f"/api/v1/media-assets/{sample_media_asset.id}/transcription")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @patch("app.db.job_repository.JobRepository.reserve_transcription_retry")
    def test_retry_transcription(
        self, mock_reserve_retry, client, mock_sync_session, sample_media_asset, sample_source_record
    ):
        """Test retrying transcription."""
        import uuid
        failed_job_id = str(uuid.uuid4())
        mock_reserve_retry.return_value = ("test-job-id", "test-identity-hash")
        
        # Mock the failed job lookup - need to handle the complex query with join
        mock_job = Mock()
        mock_job.id = failed_job_id
        mock_job.workspace_id = "test_workspace"
        mock_job.submitted_by_user_id = "test-user-id"
        mock_job.job_kind = "transcription"
        mock_job.status = "failed"
        
        mock_result = Mock()
        mock_result.scalars.return_value.first.return_value = mock_job
        mock_sync_session.execute.return_value = mock_result
        
        # Mock db.get(MediaAsset, ...) which is called inside reserve_transcription_retry
        mock_media = Mock()
        mock_media.id = sample_media_asset.id
        mock_media.asset_role = "original"
        mock_media.workspace_id = "test_workspace"
        mock_sync_session.get.return_value = mock_media

        response = client.post(
            f"/api/v1/media-assets/{sample_media_asset.id}/transcribe/retry",
            json={"language": "en"},
        )

        assert response.status_code == 202
        data = response.json()
        assert data["media_asset_id"] == sample_media_asset.id
        assert data["job_id"] == "test-job-id"
        assert data["status"] == "queued"
        assert data["progress_percent"] == 0
        mock_reserve_retry.assert_called_once()

    @patch("app.db.job_repository.JobRepository.reserve_transcription_retry")
    @patch("app.db.job_repository.JobRepository")
    def test_retry_transcription_not_in_failed_state(
        self, mock_job_repo_class, mock_reserve_retry, client, mock_sync_session, sample_media_asset, sample_source_record
    ):
        """Test retrying transcription when no failed job found."""
        from app.db.job_repository import RetryTargetNotFound
        mock_reserve_retry.side_effect = RetryTargetNotFound
        mock_sync_session.get.return_value = sample_media_asset
        
        # Mock the failed job lookup - return None
        mock_result = Mock()
        mock_result.scalars.return_value.first.return_value = None
        mock_sync_session.execute.return_value = mock_result

        response = client.post(
            f"/api/v1/media-assets/{sample_media_asset.id}/transcribe/retry",
            json={"language": "en"},
        )

        assert response.status_code == 404
        assert "no failed transcription job found" in response.json()["detail"].lower()
        mock_reserve_retry.assert_not_called()

    def test_list_transcripts(self, client, mock_session, sample_media_asset, sample_transcript):
        """Test listing transcripts for a media asset."""
        # The endpoint now checks workspace_id, so set it on the media asset
        sample_media_asset.workspace_id = "test_workspace"
        
        # Mock db.get for media asset lookup
        mock_session.get.return_value = sample_media_asset
        
        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = [sample_transcript]
        mock_session.execute.return_value = mock_result

        response = client.get(f"/api/v1/media-assets/{sample_media_asset.id}/transcripts")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == sample_transcript.id
        assert data[0]["media_asset_id"] == sample_media_asset.id

    def test_get_transcript_detail(self, client, mock_session, sample_media_asset, sample_transcript, sample_segments):
        """Test getting transcript detail with segments."""
        mock_session.get.side_effect = [sample_media_asset, sample_transcript]

        segments_result = Mock()
        segments_result.scalars.return_value.all.return_value = sample_segments
        mock_session.execute.return_value = segments_result

        response = client.get(f"/api/v1/media-assets/{sample_media_asset.id}/transcripts/{sample_transcript.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sample_transcript.id
        assert data["media_asset_id"] == sample_media_asset.id
        assert data["segment_count"] == 2
        assert data["total_duration_ms"] == 20000

    def test_get_transcript_detail_not_found(self, client, mock_session, sample_media_asset):
        """Test getting transcript detail when transcript doesn't exist."""
        mock_session.get.side_effect = [sample_media_asset, None]

        response = client.get(f"/api/v1/media-assets/{sample_media_asset.id}/transcripts/{uuid4()}")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
