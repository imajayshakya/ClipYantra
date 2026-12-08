"""Unit tests for provider base classes and data models."""

import pytest
from pydantic import ValidationError

from app.providers.base import (
    EvaluationProvider,
    ProviderCapability,
    EvaluationRequest,
    EvaluationResult,
    EvaluationScores,
    ClipBoundaries,
    CapabilityError,
)


class TestProviderCapability:
    """Tests for ProviderCapability model."""

    def test_valid_capability(self):
        """Test creating a valid provider capability."""
        cap = ProviderCapability(
            provider_name="test",
            model_id="test-model",
            supported_modalities=["text", "image"],
            supported_languages=["en", "hi"],
            max_context_tokens=100000,
            supports_structured_output=True,
            supports_streaming=True,
            cost_per_1m_input_usd=0.50,
            cost_per_1m_output_usd=1.50,
            rate_limit_rpm=100,
            rate_limit_tpm=50000,
            data_retention="30_days",
            zero_retention_available=False,
        )
        assert cap.provider_name == "test"
        assert cap.model_id == "test-model"
        assert "text" in cap.supported_modalities

    def test_invalid_cost_negative(self):
        """Test that negative costs raise validation error."""
        with pytest.raises(ValidationError):
            ProviderCapability(
                provider_name="test",
                model_id="test",
                supported_modalities=["text"],
                supported_languages=["en"],
                max_context_tokens=1000,
                supports_structured_output=True,
                supports_streaming=True,
                cost_per_1m_input_usd=-1.0,
                cost_per_1m_output_usd=1.0,
                rate_limit_rpm=100,
                rate_limit_tpm=1000,
                data_retention="30_days",
                zero_retention_available=False,
            )


class TestEvaluationScores:
    """Tests for EvaluationScores model."""

    def test_valid_scores(self):
        """Test creating valid evaluation scores."""
        scores = EvaluationScores(
            engagement_score=0.8,
            clarity_score=0.9,
            completeness_score=0.7,
            viral_potential_score=0.6,
            informational_value_score=0.8,
            entertainment_value_score=0.5,
            production_quality_score=0.9,
            audience_match_score=0.7,
        )
        assert scores.engagement_score == 0.8

    def test_score_out_of_range(self):
        """Test that scores outside 0-1 raise validation error."""
        with pytest.raises(ValidationError):
            EvaluationScores(
                engagement_score=1.5,  # > 1
                clarity_score=0.5,
                completeness_score=0.5,
                viral_potential_score=0.5,
                informational_value_score=0.5,
                entertainment_value_score=0.5,
                production_quality_score=0.5,
                audience_match_score=0.5,
            )

    def test_score_negative(self):
        """Test that negative scores raise validation error."""
        with pytest.raises(ValidationError):
            EvaluationScores(
                engagement_score=-0.1,
                clarity_score=0.5,
                completeness_score=0.5,
                viral_potential_score=0.5,
                informational_value_score=0.5,
                entertainment_value_score=0.5,
                production_quality_score=0.5,
                audience_match_score=0.5,
            )


class TestClipBoundaries:
    """Tests for ClipBoundaries model."""

    def test_valid_boundaries(self):
        """Test creating valid clip boundaries."""
        boundaries = ClipBoundaries(
            start_time=10.5,
            end_time=45.0,
            rationale="Strong hook and complete thought",
        )
        assert boundaries.start_time == 10.5
        assert boundaries.end_time == 45.0

    def test_end_before_start(self):
        """Test that end_time < start_time raises validation error."""
        with pytest.raises(ValidationError):
            ClipBoundaries(
                start_time=45.0,
                end_time=10.5,
                rationale="Invalid",
            )

    def test_negative_times(self):
        """Test that negative times raise validation error."""
        with pytest.raises(ValidationError):
            ClipBoundaries(
                start_time=-5.0,
                end_time=10.0,
                rationale="Negative start",
            )


class TestEvaluationRequest:
    """Tests for EvaluationRequest model."""

    def test_valid_request(self):
        """Test creating a valid evaluation request."""
        request = EvaluationRequest(
            candidate_id="cand_123",
            transcript="This is a test transcript",
            keyframes=[],
            content_profile="podcast",
        )
        assert request.candidate_id == "cand_123"
        assert request.content_profile == "podcast"

    def test_request_with_keyframes(self):
        """Test request with keyframe inputs."""
        from app.providers.base import EvaluationRequest, KeyframeInput
        request = EvaluationRequest(
            candidate_id="cand_123",
            transcript="This is a test transcript with keyframes",
            keyframes=[
                KeyframeInput(
                    uri="data:image/jpeg;base64,abc123",
                    mime_type="image/jpeg",
                    timestamp_ms=5000,
                ),
            ],
            content_profile="general",
        )
        assert len(request.keyframes) == 1
        assert request.keyframes[0].mime_type == "image/jpeg"


class TestEvaluationResult:
    """Tests for EvaluationResult model."""

    def test_valid_result(self):
        """Test creating a valid evaluation result."""
        scores = EvaluationScores(
            engagement_score=0.8,
            clarity_score=0.9,
            completeness_score=0.7,
            viral_potential_score=0.6,
            informational_value_score=0.8,
            entertainment_value_score=0.5,
            production_quality_score=0.9,
            audience_match_score=0.7,
        )
        boundaries = ClipBoundaries(
            start_time=10.0,
            end_time=45.0,
            rationale="Good clip",
        )
        result = EvaluationResult(
            candidate_id="cand_123",
            scores=scores,
            clip_boundaries=boundaries,
            overall_rationale="Strong candidate",
            confidence=0.85,
            model_id="test-model",
            input_tokens=1000,
            output_tokens=200,
            latency_ms=1500,
        )
        assert result.candidate_id == "cand_123"
        assert result.confidence == 0.85


class TestCapabilityError:
    """Tests for CapabilityError exception."""

    def test_error_attributes(self):
        """Test CapabilityError stores all attributes."""
        error = CapabilityError(
            message="Language not supported",
            provider_id="test-provider",
            capability="language:hi",
        )
        assert str(error) == "Language not supported"
        assert error.provider_id == "test-provider"
        assert error.capability == "language:hi"