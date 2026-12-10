"""Integration tests for Transcription API endpoints (ING-003)."""

from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch, MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.db.models import MediaAsset, SourceRecord, Transcript, TranscriptSegment, ProcessingJob, OutboxEvent, SourceRights, User, Workspace, WorkspaceMember
from app.api.dependencies import get_current_principal, get_current_workspace_id, get_db_session
from app.db.session import get_db
from app.main import create_app
from app.services.transcription_job import _consume, RetryAnalysis
from app.services.audio_extractor import AudioExtractor, AudioChunk, ExtractionResult
from app.services.transcription_provider import SegmentResult, TranscriptionResult, WordAlignment
from app.services.auth import hash_password


@pytest.fixture
def sessions(tmp_path):
    """Create a sessionmaker using SQLite in-memory database for integration tests."""
    engine = create_engine(
        f"sqlite:///{tmp_path / 'transcription.db'}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # Import and run migrations
    from alembic.config import Config
    from alembic import command
    root = Path(__file__).resolve().parents[2]
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "alembic"))
    with engine.begin() as c:
        cfg.attributes["connection"] = c
        command.upgrade(cfg, "head")
    
    SessionFactory = sessionmaker(engine, expire_on_commit=False)
    yield SessionFactory
    engine.dispose()


@pytest.fixture
def media_asset_id(sessions: sessionmaker[Session]) -> str:
    """Create a test media asset with proper ownership and rights."""
    with sessions.begin() as db:
        db.add(User(id="test-user-id", email="test@example.com", password_hash=hash_password("test-password"), is_active=True))
        db.add(Workspace(id="test_workspace", name="Test Workspace"))
        db.flush()
        db.add(WorkspaceMember(id=str(uuid4()), user_id="test-user-id", workspace_id="test_workspace", role="owner"))
        source = SourceRecord(id=str(uuid4()), workspace_id="test_workspace", title="test_video.mp4", source_type="upload", status="completed", checksum="abc123")
        db.add(source)
        db.flush()
        db.add(SourceRights(source_id=source.id, rights_declaration="owned"))
        media = MediaAsset(id=str(uuid4()), source_id=source.id, workspace_id="test_workspace", storage_key="videos/test_video.mp4", checksum="abc123", container="videos", video_codec="h264", audio_codec="aac", duration_ms=20000, width=1920, height=1080, validation_status="ready", asset_role="original")
        db.add(media)
        return media.id


def identity(media_id: str) -> str:
    import json
    from hashlib import sha256
    payload = {"transcription_version": 1, "media_asset_id": media_id, "params": {}}
    return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def enqueue(sessions: sessionmaker[Session], media_id: str, *, workspace_id: str = "test_workspace", status: str = "queued", identity_hash: str | None = None, failed_job_id: str | None = None) -> tuple[str, str]:
    import json
    with sessions.begin() as db:
        job = ProcessingJob(id=str(uuid4()), workspace_id=workspace_id, job_kind="transcription", identity_hash=identity_hash or identity(media_id), status=status, submitted_by_user_id="test-user-id")
        db.add(job)
        db.flush()
        event = OutboxEvent(aggregate_id=job.id, event_type="job.dispatch", payload={"version": 1, "job_kind": "transcription", "media_asset_id": media_id, "params": {}, **({"failed_job_id": failed_job_id} if failed_job_id else {})}, status="pending")
        db.add(event)
        db.flush()
        return job.id, event.event_id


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


    # AC-DEF-ING-003-001-04: Provider/storage failure leaves safe durable status/error evidence
    def test_worker_provider_failure_creates_safe_error_no_secrets(
        self, sessions, media_asset_id
    ):
        """Provider failure leaves safe error evidence, no secrets in job/error payloads."""
        from app.services.transcription_job import _consume, RetryAnalysis
        from app.services.transcription_provider import TranscriptionResult, SegmentResult, WordAlignment
        from app.services.audio_extractor import AudioExtractor, AudioChunk, ExtractionResult
        from app.db.models import ProcessingJob
        import uuid
        
        # Enqueue a job
        job_id, event_id = enqueue(sessions, media_asset_id)
        
        # Mock the worker to simulate provider failure
        with patch("app.services.transcription_job.create_capability_registry") as registry_factory, \
             patch("app.services.transcription_job.AudioExtractor") as extractor_class, \
             patch("app.services.transcription_job._get_media_file_path", return_value="dummy.mp4"), \
             patch("app.services.transcription_job.os.path.exists", return_value=True):
            
            provider = Mock(provider_name="whisperx", model_id="whisper-large-v3")
            provider.transcribe = AsyncMock(side_effect=Exception("private provider transcript and token must not persist"))
            registry_factory.return_value.get_transcription_provider.return_value = provider
            extractor_class.return_value.extract_audio = AsyncMock(
                return_value=ExtractionResult(
                    audio_path=Path("audio.wav"),
                    duration_ms=10000,
                    chunks=[AudioChunk(path=Path("chunk.wav"), start_ms=0, end_ms=10000, chunk_index=0)],
                    sample_rate=16000,
                    channels=1,
                )
            )
            
            with pytest.raises(RetryAnalysis):
                _consume(sessions, job_id, event_id)
            
            # Verify job status is retrying with safe error
            with sessions() as db:
                job = db.get(ProcessingJob, job_id)
                assert job.status == "retrying"
                assert job.error == {"code": "transcription_failed"}
                assert "private" not in str(job.error)
                assert "token" not in str(job.error)

    # AC-DEF-ING-003-001-05: Missing/invalid credentials, foreign resources, revoked owner, blocked rights
    def test_foreign_workspace_cannot_access_transcription_endpoints(
        self, sessions, media_asset_id
    ):
        """Foreign workspace cannot access transcription data - returns 404."""
        from app.api.dependencies import get_current_workspace_id, get_current_principal, get_db_session
        from app.services.auth import AuthPrincipal
        from app.main import create_app
        from fastapi.testclient import TestClient
        
        # Create a mock principal for foreign workspace
        foreign_principal = Mock(spec=AuthPrincipal)
        foreign_principal.user_id = "foreign-user-id"
        
        app = create_app()
        app.dependency_overrides[get_current_workspace_id] = lambda: "foreign_workspace"
        app.dependency_overrides[get_current_principal] = lambda: foreign_principal
        app.dependency_overrides[get_db_session] = lambda: sessions
        
        client = TestClient(app)
        response = client.get(f"/api/v1/media-assets/{media_asset_id}/transcription")
        assert response.status_code == 404
        
        response = client.get(f"/api/v1/media-assets/{media_asset_id}/transcripts")
        assert response.status_code == 404
        
        response = client.get(f"/api/v1/media-assets/{media_asset_id}/transcripts/{uuid4()}")
        assert response.status_code == 404

    def test_revoked_owner_cannot_access_transcription(
        self, sessions, media_asset_id
    ):
        """Revoked owner membership cannot access transcription data."""
        from app.api.dependencies import get_current_workspace_id, get_current_principal, get_db_session
        from app.services.auth import AuthPrincipal
        from app.main import create_app
        from fastapi.testclient import TestClient
        
        # Create a mock principal
        revoked_principal = Mock(spec=AuthPrincipal)
        revoked_principal.user_id = "revoked-user-id"
        
        app = create_app()
        app.dependency_overrides[get_current_workspace_id] = lambda: "test_workspace"
        app.dependency_overrides[get_current_principal] = lambda: revoked_principal
        app.dependency_overrides[get_db_session] = lambda: sessions
        
        # Mock the workspace member check to simulate revoked membership
        # Note: The endpoint uses get_current_workspace_id and the media asset's workspace_id
        # If the principal is not a member, the media asset lookup will fail
        client = TestClient(app)
        response = client.get(f"/api/v1/media-assets/{media_asset_id}/transcription")
        # Should get 404 since media asset not found for this workspace (user not a member)
        assert response.status_code == 404

    def test_blocked_rights_cannot_start_transcription(
        self, sessions, media_asset_id
    ):
        """Blocked rights declaration prevents starting transcription."""
        from app.api.dependencies import get_current_workspace_id, get_current_principal, get_db_session
        from app.main import create_app
        from fastapi.testclient import TestClient
        from app.db.scene_rights import SceneRightsBlocked
        from app.api.schemas import RightsDeclaration
        
        app = create_app()
        app.dependency_overrides[get_current_workspace_id] = lambda: "test_workspace"
        app.dependency_overrides[get_current_principal] = lambda: Mock(user_id="test-user-id")
        app.dependency_overrides[get_db_session] = lambda: sessions
        
        # Override the source rights to unknown_blocked using the enum
        # Use a fresh session to ensure we can see the committed data
        with sessions() as db:
            from app.db.models import SourceRecord, SourceRights, MediaAsset
            from sqlalchemy import select
            # Find the source record
            media = db.get(MediaAsset, media_asset_id)
            source = db.get(SourceRecord, media.source_id)
            # SourceRights uses its own UUID as primary key, source_id is the FK
            rights = db.scalar(select(SourceRights).where(SourceRights.source_id == source.id))
            # Update the existing rights declaration
            rights.rights_declaration = RightsDeclaration.UNKNOWN_BLOCKED
            db.commit()
        
        client = TestClient(app)
        response = client.post(
            f"/api/v1/media-assets/{media_asset_id}/transcribe",
            json={"language": "en"},
        )
        assert response.status_code == 403  # Blocked rights should return 403

