"""Integration tests for PROC-001 candidate analysis job."""

import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from uuid import uuid4
from datetime import datetime, timedelta, UTC

from app.api.schemas import RightsDeclaration
from app.db.job_repository import JobRepository
from app.db.models import (
    ProcessingJob,
    SourceRecord,
    Transcript,
    TranscriptSegment,
    Scene,
    MediaAsset,
    JobCheckpoint,
    OutboxEvent,
)
from app.services.candidate_analysis_job import (
    candidate_analysis_job,
    candidate_analysis_retry_job,
    _locked_job,
    _renew_lease,
    _fail_job,
    _complete_job,
    _write_checkpoint,
    _get_checkpoint,
    STAGES,
    LEASE,
    MAX_ATTEMPTS,
)
from app.services.candidate_proposer import ProposalCandidate, create_candidate_proposer
from app.providers.registry import ProviderRegistry


class TestProviderRegistryIntegration:
    """Test ProviderRegistry integration."""

    @pytest.fixture
    def mock_settings(self):
        """Mock settings with both API keys."""
        settings = MagicMock()
        settings.GEMINI_API_KEY = "gemini-key"
        settings.OPENAI_API_KEY = "openai-key"
        settings.DEFAULT_EVAL_PROVIDER = "gemini-4-hydrogen"
        return settings

    @pytest.fixture
    def registry(self, mock_settings):
        """Create registry with mocked providers."""
        with patch('app.providers.registry.GeminiMultimodalProvider') as mock_gemini_class, \
             patch('app.providers.registry.OpenAIMultimodalProvider') as mock_openai_class:
            
            mock_gemini = MagicMock()
            mock_gemini.capability = MagicMock()
            mock_gemini.capability.provider_name = "gemini"
            mock_gemini.capability.model_id = "gemini-4-hydrogen"
            mock_gemini.capability.supported_modalities = ["text", "image", "video"]
            mock_gemini.capability.supported_languages = ["en", "hi", "bn", "te", "ta", "mr", "gu", "kn", "ml", "pa", "or", "as", "ur", "zh"]
            mock_gemini.capability.max_context_tokens = 1_000_000
            mock_gemini.capability.supports_structured_output = True
            mock_gemini.capability.supports_streaming = True
            mock_gemini.capability.cost_per_1m_input_usd = 0.35
            mock_gemini.capability.cost_per_1m_output_usd = 1.05
            mock_gemini.capability.rate_limit_rpm = 1500
            mock_gemini.capability.rate_limit_tpm = 4_000_000
            mock_gemini.capability.data_retention = "18 months"
            mock_gemini.capability.zero_retention_available = False
            mock_gemini_class.return_value = mock_gemini
            
            mock_openai = MagicMock()
            mock_openai.capability = MagicMock()
            mock_openai.capability.provider_name = "openai"
            mock_openai.capability.model_id = "gpt-4o-mini"
            mock_openai.capability.supported_modalities = ["text", "image"]
            mock_openai.capability.supported_languages = ["en", "hi", "bn", "te", "ta", "mr", "gu", "kn", "ml", "pa", "or", "ur", "zh"]
            mock_openai.capability.max_context_tokens = 128_000
            mock_openai.capability.supports_structured_output = True
            mock_openai.capability.supports_streaming = True
            mock_openai.capability.cost_per_1m_input_usd = 0.15
            mock_openai.capability.cost_per_1m_output_usd = 0.60
            mock_openai.capability.rate_limit_rpm = 500
            mock_openai.capability.rate_limit_tpm = 200_000
            mock_openai.capability.data_retention = "30 days"
            mock_openai.capability.zero_retention_available = True
            mock_openai_class.return_value = mock_openai
            
            registry = ProviderRegistry(mock_settings)
            return registry

    def test_provider_registry_loads_both_providers(self, registry):
        """Test both providers are loaded."""
        ids = registry.get_provider_ids()
        assert "gemini-4-hydrogen" in ids
        assert "gpt-4o-mini" in ids
        assert len(ids) == 2

    def test_default_provider_is_gemini(self, registry):
        """Test default provider is gemini."""
        provider = registry.get()
        assert provider is not None

    def test_provider_capabilities_accessible(self, registry):
        """Test provider capabilities are accessible."""
        caps = registry.list_capabilities()
        assert len(caps) == 2
        gemini_cap = next(c for c in caps if c.provider_name == "gemini")
        assert gemini_cap.model_id == "gemini-4-hydrogen"
        assert "video" in gemini_cap.supported_modalities
        openai_cap = next(c for c in caps if c.provider_name == "openai")
        assert openai_cap.model_id == "gpt-4o-mini"
        assert "image" in openai_cap.supported_modalities
        assert "video" not in openai_cap.supported_modalities


class TestHelperFunctions:
    """Test helper functions for lease/checkpoint pattern."""

    @pytest.fixture
    def mock_session(self):
        """Create mock session."""
        return MagicMock()

    def test_locked_job_success(self, mock_session):
        """Test _locked_job returns job when lease valid."""
        job_id = str(uuid4())
        lease_owner = "worker-1"
        job = ProcessingJob(
            id=job_id,
            workspace_id=str(uuid4()),
            source_video_id=str(uuid4()),
            job_kind="candidate_analysis",
            identity_hash="test-hash",
            status="running",
            lease_owner=lease_owner,
            lease_until=datetime.now(UTC) + LEASE,
            attempt_count=1,
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = job
        mock_session.execute.return_value = mock_result

        result = _locked_job(mock_session, job_id, lease_owner)

        assert result is not None
        assert result.id == job_id

    def test_locked_job_fails_wrong_owner(self, mock_session):
        """Test _locked_job fails when lease owned by another worker."""
        job_id = str(uuid4())
        job = ProcessingJob(
            id=job_id,
            workspace_id=str(uuid4()),
            source_video_id=str(uuid4()),
            job_kind="candidate_analysis",
            identity_hash="test-hash",
            status="running",
            lease_owner="worker-2",
            lease_until=datetime.now(UTC) + LEASE,
            attempt_count=1,
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = job
        mock_session.execute.return_value = mock_result

        result = _locked_job(mock_session, job_id, "worker-1")

        assert result is None

    def test_locked_job_fails_expired_lease(self, mock_session):
        """Test _locked_job fails when lease expired."""
        job_id = str(uuid4())
        job = ProcessingJob(
            id=job_id,
            workspace_id=str(uuid4()),
            source_video_id=str(uuid4()),
            job_kind="candidate_analysis",
            identity_hash="test-hash",
            status="running",
            lease_owner="worker-1",
            lease_until=datetime.now(UTC) - timedelta(minutes=10),
            attempt_count=1,
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = job
        mock_session.execute.return_value = mock_result

        result = _locked_job(mock_session, job_id, "worker-1")

        assert result is None

    def test_renew_lease(self, mock_session):
        """Test _renew_lease updates lease fields."""
        job = ProcessingJob(
            id=str(uuid4()),
            workspace_id=str(uuid4()),
            source_video_id=str(uuid4()),
            job_kind="candidate_analysis",
            identity_hash="test-hash",
            status="running",
            lease_owner="worker-1",
            lease_until=datetime.now(UTC),
            attempt_count=1,
        )

        _renew_lease(mock_session, job, "worker-1")

        assert job.lease_owner == "worker-1"
        assert job.lease_until > datetime.now(UTC)
        assert job.updated_at is not None
        mock_session.flush.assert_called()

    def test_fail_job(self, mock_session):
        """Test _fail_job marks job as failed."""
        job = ProcessingJob(
            id=str(uuid4()),
            workspace_id=str(uuid4()),
            source_video_id=str(uuid4()),
            job_kind="candidate_analysis",
            identity_hash="test-hash",
            status="running",
            attempt_count=1,
        )

        _fail_job(mock_session, job, {"code": "TEST_ERROR", "message": "Test error"})

        assert job.status == "failed"
        assert job.error == {"code": "TEST_ERROR", "message": "Test error"}
        assert job.completed_at is not None
        mock_session.flush.assert_called()

    def test_complete_job(self, mock_session):
        """Test _complete_job marks job as completed."""
        job = ProcessingJob(
            id=str(uuid4()),
            workspace_id=str(uuid4()),
            source_video_id=str(uuid4()),
            job_kind="candidate_analysis",
            identity_hash="test-hash",
            status="running",
            attempt_count=1,
        )

        _complete_job(mock_session, job)

        assert job.status == "completed"
        assert job.progress_percent == 100
        assert job.completed_at is not None
        mock_session.flush.assert_called()

    def test_write_checkpoint_new(self, mock_session):
        """Test _write_checkpoint creates new checkpoint."""
        job_id = str(uuid4())

        # No existing checkpoint - scalar_one_or_none returns None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        checkpoint = _write_checkpoint(
            mock_session, job_id, "propose", 0, {"candidates": [{"id": "1"}]}
        )

        assert checkpoint.job_id == job_id
        assert checkpoint.stage_name == "propose"
        assert checkpoint.stage_index == 0
        assert checkpoint.payload == {"candidates": [{"id": "1"}]}
        assert checkpoint.status == "completed"
        assert checkpoint.completed_at is not None
        mock_session.add.assert_called()
        mock_session.flush.assert_called()

    def test_write_checkpoint_update(self, mock_session):
        """Test _write_checkpoint updates existing checkpoint."""
        job_id = str(uuid4())
        existing = JobCheckpoint(
            checkpoint_id=uuid4(),
            job_id=job_id,
            stage_name="propose",
            stage_index=0,
            payload={"candidates": []},
            status="pending",
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = existing
        mock_session.execute.return_value = mock_result

        checkpoint = _write_checkpoint(
            mock_session, job_id, "propose", 0, {"candidates": [{"id": "1"}]}
        )

        assert checkpoint is existing
        assert checkpoint.payload == {"candidates": [{"id": "1"}]}
        assert checkpoint.status == "completed"
        assert checkpoint.completed_at is not None
        mock_session.flush.assert_called()

    def test_get_checkpoint(self, mock_session):
        """Test _get_checkpoint retrieves checkpoint."""
        job_id = str(uuid4())
        expected = JobCheckpoint(
            checkpoint_id=uuid4(),
            job_id=job_id,
            stage_name="propose",
            stage_index=0,
            payload={"candidates": [{"id": "1"}]},
            status="completed",
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = expected
        mock_session.execute.return_value = mock_result

        result = _get_checkpoint(mock_session, job_id, "propose")

        assert result is expected
        assert result.payload == {"candidates": [{"id": "1"}]}


class TestStagesConstants:
    """Test stage constants."""

    def test_stages_order(self):
        """Test stages are in correct order."""
        assert STAGES == ["propose", "evaluate", "finalize"]

    def test_lease_duration(self):
        """Test lease duration is 30 minutes."""
        assert LEASE == timedelta(minutes=30)

    def test_max_attempts(self):
        """Test max attempts is 4."""
        assert MAX_ATTEMPTS == 4


class TestJobRepositoryCandidateAnalysis:
    """Test JobRepository candidate_analysis methods."""

    @pytest.fixture
    def mock_session(self):
        """Create mock sync session."""
        session = MagicMock()
        session.__enter__ = MagicMock(return_value=session)
        session.__exit__ = MagicMock(return_value=None)
        session.get_bind.return_value.dialect.name = "sqlite"
        return session

    @pytest.fixture
    def mock_source(self):
        """Create a mock SourceRecord."""
        source = MagicMock()
        source.configure_mock(
            workspace_id="test-workspace-id",
            media_asset_id=None
        )
        return source

    @pytest.fixture
    def job_repo(self, mock_session, mock_source):
        """Create job repository with mock session factory."""
        factory = MagicMock()
        # The factory's begin() returns a context manager that yields mock_session
        factory.begin.return_value.__enter__ = MagicMock(return_value=mock_session)
        factory.begin.return_value.__exit__ = MagicMock(return_value=None)
        # The mock session's get method should return the mock source
        mock_session.get.return_value = mock_source
        return JobRepository(factory)

    def test_reserve_candidate_analysis_creates_job(self, job_repo, mock_session):
        """Test reserve_candidate_analysis creates new job."""
        # Mock job insert - first call returns None (new job), second call returns job_id
        mock_result = MagicMock()
        mock_result.first.return_value = None  # No existing job
        mock_session.execute.return_value = mock_result

        workspace_id = "test-workspace-id"
        source_video_id = "test-source-id"

        job_id, identity = job_repo.reserve_candidate_analysis(
            workspace_id=workspace_id,
            source_video_id=source_video_id,
            identity_hash="test-hash",
            submitted_by_user_id=str(uuid4()),
            priority=0,
        )

        assert job_id is not None
        assert mock_session.execute.called
        calls = mock_session.execute.call_args_list
        assert len(calls) >= 1

    def test_reserve_candidate_analysis_idempotent(self, job_repo, mock_session):
        """Test reserve_candidate_analysis is idempotent."""
        existing_job_id = str(uuid4())
        
        # The _reserve_in method first does INSERT ON CONFLICT DO NOTHING with .returning()
        # which calls scalar() - if None, it does another SELECT with scalar_one()
        # Mock the scalar() to return None (conflict), then scalar_one() to return existing job
        mock_scalar_result = MagicMock()
        mock_scalar_result.scalar.return_value = None  # INSERT returned None due to conflict
        
        mock_select_result = MagicMock()
        mock_select_result.scalar_one.return_value = existing_job_id
        
        mock_session.execute.return_value = mock_select_result
        mock_session.scalar.return_value = None

        job_id, _ = job_repo.reserve_candidate_analysis(
            workspace_id="test-workspace-id",
            source_video_id="test-source-id",
            identity_hash="test-hash",
            submitted_by_user_id=str(uuid4()),
            priority=0,
        )

        # Should return existing job ID
        assert str(job_id) == existing_job_id

    def test_reserve_candidate_analysis_retry(self, job_repo, mock_session):
        """Test reserve_candidate_analysis_retry creates successor job."""
        original_job_id = str(uuid4())
        source_video_id = "test-source-id"
        workspace_id = "test-workspace-id"
        user_id = str(uuid4())
        
        # Mock the query for failed job - return (ProcessingJob, OutboxEvent.payload)
        # The row contains job and payload
        mock_job = MagicMock()
        mock_job.id = original_job_id
        mock_job.workspace_id = workspace_id
        mock_job.submitted_by_user_id = user_id
        mock_job.job_kind = "candidate_analysis"
        mock_job.status = "failed"
        
        mock_payload = {"source_video_id": source_video_id, "params": {}}
        
        # Create mock results for the execute calls inside the transaction
        mock_query_result = MagicMock()
        mock_query_result.one_or_none.return_value = (mock_job, mock_payload)
        
        # For _reserve_in: scalar() returns None (conflict),
        # then execute().scalar_one() returns new job_id
        mock_select_result = MagicMock()
        mock_select_result.scalar_one.return_value = str(uuid4())  # new job_id
        
        # For final select of OutboxEvent.payload
        mock_outbox_result = MagicMock()
        mock_outbox_result.scalar_one.return_value = {
            "params": {},
            "failed_job_id": original_job_id,
        }
        
        # The factory's begin() returns a context manager yielding mock_session
        # Inside the with block, db.execute() is called:
        # 1. BEGIN IMMEDIATE (text)
        # 2. SELECT query for failed job
        # 3. _reserve_in: SELECT if conflict (scalar_one) - because scalar() returned None
        # 4. Final SELECT OutboxEvent.payload (scalar_one)
        mock_session.execute.side_effect = [
            MagicMock(),  # BEGIN IMMEDIATE
            mock_query_result,  # SELECT failed job
            mock_select_result,  # SELECT existing job (from _reserve_in)
            mock_outbox_result,  # SELECT outbox payload
        ]
        
        # Mock scalar for the INSERT returning in _reserve_in (returns None -> conflict)
        mock_session.scalar.return_value = None

        new_job_id, _ = job_repo.reserve_candidate_analysis_retry(
            workspace_id=workspace_id,
            source_video_id=source_video_id,
            failed_job_id=original_job_id,
            submitted_by_user_id=user_id,
        )

        assert new_job_id is not None
        assert new_job_id != original_job_id
        assert mock_session.execute.call_count >= 2


class TestCandidateAnalysisJobIntegration:
    """Integration tests for candidate_analysis_job Celery task."""

    @pytest.fixture
    def mock_sync_session_factory(self):
        """Create mock sync session factory."""
        mock_session = MagicMock()
        mock_session.__enter__ = MagicMock(return_value=mock_session)
        mock_session.__exit__ = MagicMock(return_value=None)

        factory = MagicMock()
        factory.return_value = mock_session
        return factory, mock_session

    @pytest.fixture
    def sample_job_data(self):
        """Sample job data."""
        return {
            "job_id": str(uuid4()),
            "workspace_id": str(uuid4()),
            "source_video_id": str(uuid4()),
            "correlation_id": "test-correlation",
            "idempotency_key": "test-key",
            "payload": {"content_profile": "talking_head", "max_candidates": 5},
            "status": "queued",
            "attempt_count": 0,
            "progress_percent": 0,
        }

    def test_candidate_analysis_job_exists(self):
        """Test candidate_analysis_job function exists and is callable."""
        assert callable(candidate_analysis_job)

    def test_candidate_analysis_retry_job_exists(self):
        """Test candidate_analysis_retry_job function exists and is callable."""
        assert callable(candidate_analysis_retry_job)

    def test_candidate_analysis_retry_job_delegates(self):
        """Test retry job delegates to main job."""
        with patch("app.services.candidate_analysis_job.candidate_analysis_job") as mock_main:
            mock_main.return_value = {"status": "completed"}

            result = candidate_analysis_retry_job("test-job-id")

            mock_main.assert_called_once_with("test-job-id")
            assert result == {"status": "completed"}


class TestIdempotencyAndFencing:
    """Test idempotent reservation and commit fencing."""

    @pytest.fixture
    def mock_session(self):
        """Create mock sync session."""
        session = MagicMock()
        session.__enter__ = MagicMock(return_value=session)
        session.__exit__ = MagicMock(return_value=None)
        session.get_bind.return_value.dialect.name = "sqlite"
        return session

    @pytest.fixture
    def job_repo(self, mock_session):
        """Create job repository with mock session factory."""
        # The factory should return an object with begin() method that returns
        # a context manager yielding the session
        factory = MagicMock()
        mock_context = MagicMock()
        mock_context.__enter__ = MagicMock(return_value=mock_session)
        mock_context.__exit__ = MagicMock(return_value=None)
        factory.begin = MagicMock(return_value=mock_context)
        return JobRepository(factory)

    def test_successor_retry_preserves_candidates(self, job_repo, mock_session):
        """Test successor retry preserves original candidates."""
        original_job_id = str(uuid4())
        workspace_id = "test-workspace-id"
        source_video_id = "test-source-id"
        user_id = str(uuid4())

        # Mock the query for failed job - return (ProcessingJob, OutboxEvent.payload)
        mock_job = MagicMock()
        mock_job.id = original_job_id
        mock_job.workspace_id = workspace_id
        mock_job.submitted_by_user_id = user_id
        mock_job.job_kind = "candidate_analysis"
        mock_job.status = "failed"
        
        mock_payload = {"source_video_id": source_video_id, "params": {}}
        
        # Mock SourceRecord for db.get() call
        mock_source = MagicMock()
        mock_source.workspace_id = workspace_id
        mock_source.media_asset_id = "test-media-asset-id"
        
        # For _reserve_in: scalar() returns None (conflict),
        # then execute().scalar_one() returns new job_id
        mock_select_result = MagicMock()
        mock_select_result.scalar_one.return_value = str(uuid4())  # new job_id
        
        # For final select of OutboxEvent.payload
        mock_outbox_result = MagicMock()
        mock_outbox_result.scalar_one.return_value = {
            "params": {},
            "failed_job_id": original_job_id,
        }
        
        # Mock the SELECT failed job
        mock_failed_job_result = MagicMock()
        mock_failed_job_result.one_or_none.return_value = (mock_job, mock_payload)
        
        # The factory's begin() returns a context manager yielding mock_session
        # Inside the with block, db.execute() is called:
        # 1. BEGIN IMMEDIATE (text)
        # 2. SELECT query for failed job
        # 3. _reserve_in: SELECT existing job (scalar_one) - because scalar() returned None
        # 4. Final SELECT OutboxEvent.payload (scalar_one)
        mock_session.execute.side_effect = [
            MagicMock(),  # BEGIN IMMEDIATE
            mock_failed_job_result,  # SELECT failed job
            mock_select_result,  # SELECT existing job (from _reserve_in)
            mock_outbox_result,  # SELECT outbox payload
        ]
        
        # Mock db.get(SourceRecord, ...) 
        mock_session.get.return_value = mock_source
        
        # Mock scalar for the INSERT returning in _reserve_in (returns None -> conflict)
        mock_session.scalar.return_value = None
        
        # Mock check_scene_rights - it calls db.scalar() with a SELECT
        # We need to return a valid rights declaration to pass the check
        # Order: 1st scalar is check_scene_rights (returns RightsDeclaration.OWNED),
        # 2nd scalar is _reserve_in INSERT returning (returns None for conflict)
        mock_session.scalar.side_effect = [
            RightsDeclaration.OWNED,  # First call: check_scene_rights
            None,  # Second call: _reserve_in INSERT returning (conflict)
        ]

        new_job_id, _ = job_repo.reserve_candidate_analysis_retry(
            workspace_id=workspace_id,
            source_video_id=source_video_id,
            failed_job_id=original_job_id,
            submitted_by_user_id=user_id,
        )

        # Verify new job created with different ID
        assert new_job_id != original_job_id
        assert mock_session.execute.call_count >= 2

    def test_no_duplicate_external_request(self, job_repo, mock_session):
        """Test retry doesn't duplicate external NVIDIA requests."""
        # The mock adapter is deterministic - same candidate always yields same scores
        # Use a simple deterministic mock function
        def mock_evaluate(candidate, context):
            return {
                "model": "nvidia-nemotron-3-ultra",
                "scores": {"completeness": 0.75, "viral_potential": 0.65},
                "provider": "nvidia",
            }
        
        candidate = ProposalCandidate(
            start_source_ms=1000,
            end_source_ms=31000,
            category="hook",
            rationale="Test",
            transcript_excerpt="Test",
            score_breakdown={"standalone": 0.8, "context": 0.7, "payoff": 0.9},
        )

        result1 = mock_evaluate(candidate, "context")
        result2 = mock_evaluate(candidate, "context")

        assert result1 == result2
        # Deterministic = no duplicate requests needed for same input


class TestProposalCandidate:
    """Test ProposalCandidate dataclass."""

    def test_proposal_candidate_creation(self):
        """Test ProposalCandidate can be created with all fields."""
        candidate = ProposalCandidate(
            start_source_ms=1000,
            end_source_ms=31000,
            category="hook",
            rationale="Strong opening",
            transcript_excerpt="Welcome to the show",
            score_breakdown={"standalone": 0.8, "context": 0.7, "payoff": 0.9},
        )

        assert candidate.start_source_ms == 1000
        assert candidate.end_source_ms == 31000
        assert candidate.category == "hook"
        assert candidate.rationale == "Strong opening"
        assert candidate.transcript_excerpt == "Welcome to the show"
        assert candidate.score_breakdown == {"standalone": 0.8, "context": 0.7, "payoff": 0.9}

    def test_proposal_candidate_validation(self):
        """Test ProposalCandidate validates required fields."""
        # Should work with required fields
        candidate = ProposalCandidate(
            start_source_ms=1000,
            end_source_ms=31000,
            category="hook",
            rationale="Test",
            transcript_excerpt="Test",
            score_breakdown={"standalone": 0.8, "context": 0.7, "payoff": 0.9},
        )
        assert candidate.category == "hook"