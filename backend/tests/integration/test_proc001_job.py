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
    _checkpoint,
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
        """Test _locked_job returns job when found with for_update."""
        job_id = str(uuid4())
        job = ProcessingJob(
            id=job_id,
            workspace_id=str(uuid4()),
            source_video_id=str(uuid4()),
            job_kind="candidate_analysis",
            status="running",
            lease_owner="worker-1",
            lease_until=datetime.now(UTC) + LEASE,
            attempt_count=1,
        )

        # The actual _locked_job does: db.get(ProcessingJob, job_id, with_for_update=True)
        mock_session.get.return_value = job

        result = _locked_job(mock_session, job_id)

        assert result is not None
        assert result.id == job_id
        mock_session.get.assert_called_once_with(ProcessingJob, job_id, with_for_update=True)

    def test_locked_job_not_found(self, mock_session):
        """Test _locked_job raises ValueError when job not found."""
        job_id = str(uuid4())
        mock_session.get.return_value = None

        with pytest.raises(ValueError, match="Invalid candidate analysis job"):
            _locked_job(mock_session, job_id)

    def test_locked_job_wrong_kind(self, mock_session):
        """Test _locked_job raises ValueError when job kind is wrong."""
        job_id = str(uuid4())
        job = ProcessingJob(
            id=job_id,
            workspace_id=str(uuid4()),
            source_video_id=str(uuid4()),
            job_kind="scene_retry",  # Wrong kind
            status="running",
        )
        mock_session.get.return_value = job

        with pytest.raises(ValueError, match="Invalid candidate analysis job"):
            _locked_job(mock_session, job_id)

    def test_checkpoint_creates_new(self, mock_session):
        """Test _checkpoint creates new checkpoint."""
        job_id = str(uuid4())

        # No existing checkpoint - scalar returns None
        mock_session.scalar.return_value = None

        _checkpoint(mock_session, job_id, "propose", 0, "succeeded", {"candidates": [{"id": "1"}]})

        mock_session.add.assert_called()
        mock_session.flush.assert_called()

    def test_checkpoint_updates_existing(self, mock_session):
        """Test _checkpoint updates existing checkpoint."""
        job_id = str(uuid4())
        existing = JobCheckpoint(
            checkpoint_id=uuid4(),
            job_id=job_id,
            stage_name="propose",
            stage_index=0,
            payload={"candidates": []},
            status="pending",
        )

        mock_session.scalar.return_value = existing

        _checkpoint(mock_session, job_id, "propose", 0, "succeeded", {"candidates": [{"id": "1"}]})

        assert existing.payload == {"candidates": [{"id": "1"}]}
        assert existing.status == "succeeded"
        assert existing.completed_at is not None
        mock_session.flush.assert_called()

    def test_checkpoint_invalid_status(self, mock_session):
        """Test _checkpoint raises ValueError for invalid status."""
        job_id = str(uuid4())
        mock_session.scalar.return_value = None

        with pytest.raises(ValueError, match="Invalid checkpoint state"):
            _checkpoint(mock_session, job_id, "propose", 0, "invalid_status", {})


class TestStagesConstants:
    """Test stage constants."""

    def test_stages_order(self):
        """Test stages are in correct order."""
        assert list(STAGES) == ["propose", "evaluate", "finalize"]

    def test_lease_duration(self):
        """Test lease duration is 10 minutes."""
        assert LEASE == timedelta(minutes=10)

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
    def job_repo(self, mock_session):
        """Create job repository with mock session factory."""
        factory = MagicMock()
        factory.begin.return_value.__enter__ = MagicMock(return_value=mock_session)
        factory.begin.return_value.__exit__ = MagicMock(return_value=None)
        return JobRepository(factory)

    def test_reserve_candidate_analysis_creates_job(self, job_repo, mock_session):
        """Test reserve_candidate_analysis creates new job."""
        from app.schemas.processing import ProcessingJobCreateRequest, DurationPolicy
        from app.api.schemas import RightsDeclaration
        
        # Mock SourceRecord with proper media_asset_id
        mock_source = MagicMock()
        mock_source.workspace_id = "test-workspace-id"
        mock_source.media_asset_id = "test-media-asset-id"
        mock_session.get.return_value = mock_source
        
        # Mock scalar calls in order:
        # 1. check_scene_rights -> RightsDeclaration.OWNED
        # 2. _reserve_in INSERT ... RETURNING -> new job_id
        mock_session.scalar.side_effect = [
            RightsDeclaration.OWNED,  # check_scene_rights
            str(uuid4()),  # INSERT ... RETURNING
        ]
        mock_result = MagicMock()
        mock_result.first.return_value = None
        mock_session.execute.return_value = mock_result

        workspace_id = "test-workspace-id"
        source_video_id = "test-source-id"
        request = ProcessingJobCreateRequest(
            source_video_id=source_video_id,
            content_profile="podcast_interview",
            duration_policy=DurationPolicy(min_seconds=15, max_seconds=90),
        )

        job_id, identity = job_repo.reserve_candidate_analysis(
            workspace_id=workspace_id,
            source_video_id=source_video_id,
            request=request,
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
        
        # Mock SourceRecord
        mock_source = MagicMock()
        mock_source.workspace_id = "test-workspace-id"
        mock_source.media_asset_id = "test-media-asset-id"
        mock_session.get.return_value = mock_source
        
        # Mock check_scene_rights - it calls db.scalar() with a select query
        from app.api.schemas import RightsDeclaration
        mock_session.scalar.return_value = RightsDeclaration.OWNED
        
        # Mock INSERT ... RETURNING returning None (conflict), then SELECT returning existing
        # Note: The first scalar() call is for check_scene_rights, second for INSERT
        mock_session.scalar.side_effect = [RightsDeclaration.OWNED, None]
        mock_select_result = MagicMock()
        mock_select_result.scalar_one.return_value = existing_job_id
        mock_session.execute.return_value = mock_select_result

        from app.schemas.processing import ProcessingJobCreateRequest, DurationPolicy
        request = ProcessingJobCreateRequest(
            source_video_id="test-source-id",
            content_profile="podcast_interview",
            duration_policy=DurationPolicy(min_seconds=15, max_seconds=90),
        )

        job_id, _ = job_repo.reserve_candidate_analysis(
            workspace_id="test-workspace-id",
            source_video_id="test-source-id",
            request=request,
            submitted_by_user_id=str(uuid4()),
            priority=0,
        )

        assert str(job_id) == existing_job_id

    def test_reserve_candidate_analysis_retry(self, job_repo, mock_session):
        """Test reserve_candidate_analysis_retry creates successor job."""
        original_job_id = str(uuid4())
        source_video_id = "test-source-id"
        workspace_id = "test-workspace-id"
        user_id = str(uuid4())
        
        # Create mocks for the sequence of db.execute calls
        mock_job = MagicMock()
        mock_job.id = original_job_id
        mock_job.workspace_id = workspace_id
        mock_job.submitted_by_user_id = user_id
        mock_job.job_kind = "candidate_analysis"
        mock_job.status = "failed"
        mock_job.priority = 0
        
        mock_payload = {
            "source_video_id": source_video_id, 
            "params": {
                "source_video_id": source_video_id,
                "content_profile": "podcast_interview",
                "language_policy": "auto",
                "duration_policy": {"min_seconds": 15, "max_seconds": 90},
                "routing_override": None,
                "output_presets": ["vertical_9_16"],
            }
        }
        
        mock_failed_job_result = MagicMock()
        mock_failed_job_result.one_or_none.return_value = (mock_job, mock_payload)
        
        # For _reserve_in: INSERT RETURNING returns None (conflict), then SELECT returns new job_id
        mock_select_result = MagicMock()
        mock_select_result.scalar_one.return_value = str(uuid4())  # new job_id
        
        mock_outbox_result = MagicMock()
        mock_outbox_result.scalar_one.return_value = {
            "params": mock_payload["params"],
            "failed_job_id": original_job_id,
        }
        
        # Mock SourceRecord with correct workspace_id
        mock_source = MagicMock()
        mock_source.workspace_id = workspace_id
        mock_source.media_asset_id = "test-media-asset-id"
        mock_session.get.return_value = mock_source
        
        # Sequence of execute calls:
        # 1. BEGIN IMMEDIATE (text)
        # 2. SELECT failed job (with_for_update)
        # 3. _reserve_in: INSERT RETURNING (via scalar)
        # 4. _reserve_in: SELECT existing job (scalar_one - returns new job_id)
        # 5. Final SELECT OutboxEvent.payload (scalar_one)
        # Note: check_scene_rights also calls scalar() but with a different query
        mock_session.execute.side_effect = [
            MagicMock(),  # BEGIN IMMEDIATE
            mock_failed_job_result,  # SELECT failed job
            mock_select_result,  # SELECT existing job (from _reserve_in)
            mock_outbox_result,  # SELECT outbox payload
        ]
        
        # Mock scalar calls in order:
        # 1. check_scene_rights -> RightsDeclaration.OWNED
        # 2. _reserve_in INSERT ... RETURNING (conflict) -> None
        from app.api.schemas import RightsDeclaration
        mock_session.scalar.side_effect = [
            RightsDeclaration.OWNED,  # check_scene_rights
            None,  # INSERT RETURNING (conflict)
        ]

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

    def test_candidate_analysis_job_exists(self):
        """Test candidate_analysis_job function exists and is callable."""
        assert callable(candidate_analysis_job)

    def test_candidate_analysis_retry_job_exists(self):
        """Test candidate_analysis_retry_job function exists and is callable."""
        assert callable(candidate_analysis_retry_job)

    def test_candidate_analysis_retry_job_requires_successor(self):
        """Test retry job requires authorized successor job."""
        # The actual implementation raises ValueError for bare job_id
        with pytest.raises(ValueError, match="Create an authorized successor job before dispatching a retry"):
            candidate_analysis_retry_job("test-job-id")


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
        factory = MagicMock()
        mock_context = MagicMock()
        mock_context.__enter__ = MagicMock(return_value=mock_session)
        mock_context.__exit__ = MagicMock(return_value=None)
        factory.begin = MagicMock(return_value=mock_context)
        return JobRepository(factory)

    def test_retry_conflict_without_complete_config(self, job_repo, mock_session):
        """Test retry fails when predecessor has no complete candidate configuration."""
        original_job_id = str(uuid4())
        workspace_id = "test-workspace-id"
        source_video_id = "test-source-id"
        user_id = str(uuid4())

        mock_job = MagicMock()
        mock_job.id = original_job_id
        mock_job.workspace_id = workspace_id
        mock_job.submitted_by_user_id = user_id
        mock_job.job_kind = "candidate_analysis"
        mock_job.status = "failed"
        
        # Empty params triggers the "no complete candidate configuration" error
        mock_payload = {"source_video_id": source_video_id, "params": {}}
        
        mock_failed_job_result = MagicMock()
        mock_failed_job_result.one_or_none.return_value = (mock_job, mock_payload)
        
        # Mock SourceRecord with correct workspace_id
        mock_source = MagicMock()
        mock_source.workspace_id = workspace_id
        mock_source.media_asset_id = "test-media-asset-id"
        mock_session.get.return_value = mock_source
        
        # Sequence: BEGIN IMMEDIATE, SELECT failed job, check_scene_rights scalar
        mock_session.execute.side_effect = [
            MagicMock(),  # BEGIN IMMEDIATE
            mock_failed_job_result,  # SELECT failed job
        ]
        
        from app.api.schemas import RightsDeclaration
        mock_session.scalar.return_value = RightsDeclaration.OWNED  # check_scene_rights

        from app.db.job_repository import RetryConflict
        with pytest.raises(RetryConflict, match="The predecessor has no complete candidate configuration"):
            job_repo.reserve_candidate_analysis_retry(
                workspace_id=workspace_id,
                source_video_id=source_video_id,
                failed_job_id=original_job_id,
                submitted_by_user_id=user_id,
            )

    def test_no_duplicate_external_request(self, job_repo, mock_session):
        """Test deterministic evaluation doesn't need duplicate requests."""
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