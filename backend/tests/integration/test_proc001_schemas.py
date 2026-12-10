"""Integration tests for PROC-001 schemas - matching frozen contracts exactly."""

import pytest
from datetime import datetime
from pydantic import ValidationError
from app.schemas.processing import (
    ProcessingJobCreateRequest,
    ProcessingJobResponse,
    CandidateResponse,
    CandidateListResponse,
    ErrorResponse,
    ScoreBreakdown,
    ProviderEvaluation,
)


class TestProcessingJobCreateRequest:
    """Test ProcessingJobCreateRequest schema (frozen contract)."""
    
    def test_valid_request_minimal(self):
        """Test valid request with only required field."""
        data = {
            "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
            "content_profile": "podcast_interview",
        }
        req = ProcessingJobCreateRequest(**data)
        assert req.content_profile == "podcast_interview"
        assert req.routing_override is None
        assert req.output_presets == ["vertical_9_16"]
        assert req.duration_policy.min_seconds is None
        assert req.duration_policy.max_seconds is None
    
    def test_valid_request_with_optional(self):
        """Test valid request with optional fields from frozen schema."""
        data = {
            "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
            "content_profile": "entertainment_funny",
            "duration_policy": {"min_seconds": 10, "max_seconds": 60},
            "routing_override": None,
            "output_presets": ["vertical_9_16"],
        }
        req = ProcessingJobCreateRequest(**data)
        assert req.content_profile == "entertainment_funny"
        assert req.duration_policy.min_seconds == 10
        assert req.duration_policy.max_seconds == 60
        assert req.routing_override is None
        assert req.output_presets == ["vertical_9_16"]
    
    def test_invalid_content_profile(self):
        """Test invalid content_profile raises error."""
        data = {
            "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
            "content_profile": "invalid_profile",
        }
        with pytest.raises(ValidationError) as exc:
            ProcessingJobCreateRequest(**data)
        assert "content_profile" in str(exc.value)
    
    def test_valid_all_profiles(self):
        """Test all four valid content profiles."""
        for profile in ["podcast_interview", "educational_technical", "gaming", "entertainment_funny"]:
            data = {
                "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
                "content_profile": profile,
            }
            req = ProcessingJobCreateRequest(**data)
            assert req.content_profile == profile
    
    def test_invalid_duration_policy_bounds(self):
        """Test min_seconds > max_seconds raises error."""
        data = {
            "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
            "content_profile": "podcast_interview",
            "duration_policy": {"min_seconds": 60, "max_seconds": 10},
        }
        with pytest.raises(ValidationError) as exc:
            ProcessingJobCreateRequest(**data)
        assert "min_seconds must not exceed max_seconds" in str(exc.value)
    
    def test_unknown_field_rejected(self):
        """Test unknown field is rejected (extra='forbid')."""
        data = {
            "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
            "content_profile": "podcast_interview",
            "unknown_field": "should_fail",
        }
        with pytest.raises(ValidationError) as exc:
            ProcessingJobCreateRequest(**data)
        assert "extra" in str(exc.value).lower() or "unknown" in str(exc.value).lower()


class TestProcessingJobResponse:
    """Test ProcessingJobResponse schema (frozen contract)."""
    
    def test_valid_response(self):
        """Test valid response with all fields from frozen schema."""
        data = {
            "job_id": "550e8400-e29b-41d4-a716-446655440000",
            "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
            "status": "pending",
            "progress_percent": None,
            "current_stage": None,
            "started_at": None,
            "completed_at": None,
            "error": None,
            "status_url": "/api/v1/jobs/550e8400-e29b-41d4-a716-446655440000/status",
            "events_url": "/api/v1/jobs/550e8400-e29b-41d4-a716-446655440000/events",
        }
        resp = ProcessingJobResponse(**data)
        assert resp.job_id == data["job_id"]
        assert resp.status == "pending"
        assert resp.events_url == data["events_url"]
        assert resp.status_url == data["status_url"]
    
    def test_valid_response_complete(self):
        """Test valid response when job is complete."""
        data = {
            "job_id": "550e8400-e29b-41d4-a716-446655440000",
            "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
            "status": "completed",
            "progress_percent": 100,
            "current_stage": "finalize",
            "started_at": datetime.utcnow().isoformat() + "Z",
            "completed_at": datetime.utcnow().isoformat() + "Z",
            "error": None,
            "status_url": "/api/v1/jobs/550e8400-e29b-41d4-a716-446655440000/status",
            "events_url": "/api/v1/jobs/550e8400-e29b-41d4-a716-446655440000/events",
        }
        resp = ProcessingJobResponse(**data)
        assert resp.status == "completed"
        assert resp.progress_percent == 100
        assert resp.current_stage == "finalize"
    
    def test_unknown_field_rejected(self):
        """Test unknown field is rejected."""
        data = {
            "job_id": "550e8400-e29b-41d4-a716-446655440000",
            "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
            "status": "pending",
            "progress_percent": None,
            "current_stage": None,
            "started_at": None,
            "completed_at": None,
            "error": None,
            "status_url": "/api/v1/jobs/550e8400-e29b-41d4-a716-446655440000/status",
            "events_url": "/api/v1/jobs/550e8400-e29b-41d4-a716-446655440000/events",
            "unknown_field": "fail",
        }
        with pytest.raises(ValidationError):
            ProcessingJobResponse(**data)


class TestScoreBreakdown:
    """Test ScoreBreakdown schema (nested in CandidateResponse)."""
    
    def test_valid_score_breakdown(self):
        """Test valid score breakdown."""
        data = {
            "standalone": 0.8,
            "context": 0.7,
            "payoff": 0.9,
        }
        sb = ScoreBreakdown(**data)
        assert sb.standalone == 0.8
        assert sb.context == 0.7
        assert sb.payoff == 0.9
    
    def test_optional_fields(self):
        """Test all fields are optional."""
        sb = ScoreBreakdown()
        assert sb.standalone is None
        assert sb.context is None
        assert sb.payoff is None
    
    def test_unknown_field_rejected(self):
        """Test unknown field is rejected."""
        with pytest.raises(ValidationError):
            ScoreBreakdown(unknown="fail")


class TestProviderEvaluation:
    """Test ProviderEvaluation schema (nested in CandidateResponse)."""
    
    def test_valid_evaluation(self):
        """Test valid provider evaluation."""
        data = {
            "provider": "nvidia",
            "model": "nemotron-3-ultra",
            "scores": {"relevance": 0.8, "quality": 0.7},
            "raw_output_ref": "s3://bucket/output.json",
            "latency_ms": 1500,
            "cost_estimate_usd": 0.002,
        }
        pe = ProviderEvaluation(**data)
        assert pe.provider == "nvidia"
        assert pe.model == "nemotron-3-ultra"
        assert pe.latency_ms == 1500
        assert pe.cost_estimate_usd == 0.002
    
    def test_unknown_field_rejected(self):
        """Test unknown field is rejected."""
        with pytest.raises(ValidationError):
            ProviderEvaluation(
                provider="nvidia",
                model="test",
                scores={},
                latency_ms=100,
                unknown="fail"
            )


class TestCandidateResponse:
    """Test CandidateResponse schema (frozen contract)."""
    
    def test_valid_candidate(self):
        """Test valid candidate response with all fields."""
        data = {
            "candidate_id": "550e8400-e29b-41d4-a716-446655440000",
            "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
            "start_source_ms": 1000,
            "end_source_ms": 31000,
            "category": "hook",
            "status": "proposed",
            "score_breakdown": {"standalone": 0.8, "context": 0.7, "payoff": 0.9},
            "rationale": "Strong opening hook",
            "transcript_excerpt": "Welcome to my channel...",
            "provider_evaluations": [
                {
                    "provider": "nvidia",
                    "model": "nemotron-3-ultra",
                    "scores": {"relevance": 0.8},
                    "latency_ms": 1500,
                }
            ],
        }
        resp = CandidateResponse(**data)
        assert resp.candidate_id == data["candidate_id"]
        assert resp.start_source_ms == 1000
        assert resp.end_source_ms == 31000
        assert resp.category == "hook"
        assert resp.provider_evaluations[0].provider == "nvidia"
    
    def test_time_range_validation(self):
        """Test that end_source_ms > start_source_ms is NOT validated by model (DB constraint)."""
        # The model doesn't validate this - it's a database check constraint
        data = {
            "candidate_id": "550e8400-e29b-41d4-a716-446655440000",
            "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
            "start_source_ms": 31000,
            "end_source_ms": 1000,  # Invalid: end < start
            "category": "hook",
            "status": "proposed",
            "score_breakdown": {},
            "rationale": "Test",
            "transcript_excerpt": "Test",
            "provider_evaluations": [],
        }
        # This should be caught by model validation (end > start is not enforced at model level)
        resp = CandidateResponse(**data)
        assert resp.start_source_ms == 31000
        assert resp.end_source_ms == 1000
    
    def test_unknown_field_rejected(self):
        """Test unknown field is rejected."""
        data = {
            "candidate_id": "550e8400-e29b-41d4-a716-446655440000",
            "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
            "start_source_ms": 1000,
            "end_source_ms": 31000,
            "category": "hook",
            "status": "proposed",
            "score_breakdown": {},
            "rationale": "Test",
            "transcript_excerpt": "Test",
            "provider_evaluations": [],
            "unknown": "fail",
        }
        with pytest.raises(ValidationError):
            CandidateResponse(**data)


class TestCandidateListResponse:
    """Test CandidateListResponse schema (frozen contract)."""
    
    def test_valid_list(self):
        """Test valid candidate list with pagination using 'items' key."""
        data = {
            "items": [
                {
                    "candidate_id": "550e8400-e29b-41d4-a716-446655440000",
                    "source_video_id": "550e8400-e29b-41d4-a716-446655440001",
                    "start_source_ms": 1000,
                    "end_source_ms": 31000,
                    "category": "hook",
                    "status": "proposed",
                    "score_breakdown": {},
                    "rationale": "Test",
                    "transcript_excerpt": "Test",
                    "provider_evaluations": [],
                }
            ],
            "total": 1,
            "next_cursor": None,
        }
        resp = CandidateListResponse(**data)
        assert len(resp.items) == 1
        assert resp.total == 1
        assert resp.next_cursor is None
    
    def test_empty_list(self):
        """Test empty candidate list."""
        data = {
            "items": [],
            "total": 0,
            "next_cursor": "cursor123",
        }
        resp = CandidateListResponse(**data)
        assert len(resp.items) == 0
        assert resp.total == 0
        assert resp.next_cursor == "cursor123"
    
    def test_unknown_field_rejected(self):
        """Test unknown field is rejected."""
        data = {
            "items": [],
            "total": 0,
            "next_cursor": None,
            "unknown": "fail",
        }
        with pytest.raises(ValidationError):
            CandidateListResponse(**data)


class TestErrorResponse:
    """Test ErrorResponse schema (frozen contract)."""
    
    def test_valid_error(self):
        """Test valid error response with all fields."""
        data = {
            "code": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "details": {"errors": [{"field": "email", "message": "Invalid email format", "type": "value_error"}]},
            "request_id": "req-123",
        }
        resp = ErrorResponse(**data)
        assert resp.code == "VALIDATION_ERROR"
        assert resp.message == "Request validation failed"
        assert resp.details == {"errors": [{"field": "email", "message": "Invalid email format", "type": "value_error"}]}
        assert resp.request_id == "req-123"
    
    def test_error_without_optional_fields(self):
        """Test error response without optional fields (details has default)."""
        data = {
            "code": "NOT_FOUND",
            "message": "Resource not found",
            "request_id": "req-456",
        }
        resp = ErrorResponse(**data)
        assert resp.code == "NOT_FOUND"
        assert resp.message == "Resource not found"
        assert resp.details == {}
        assert resp.request_id == "req-456"
    
    def test_unknown_field_rejected(self):
        """Test unknown field is rejected."""
        data = {
            "code": "VALIDATION_ERROR",
            "message": "Invalid input",
            "request_id": "req-123",
            "unknown_field": "should fail",
        }
        with pytest.raises(ValidationError):
            ErrorResponse(**data)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])