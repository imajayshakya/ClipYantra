"""Unit tests for Custom multimodal provider."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.providers.custom_multimodal import CustomMultimodalProvider, create_custom_provider
from app.providers.base import CapabilityError, EvaluationRequest, KeyframeInput


class TestCustomMultimodalProvider:
    """Tests for CustomMultimodalProvider."""

    @pytest.fixture
    def provider(self):
        """Create a provider instance with mocked httpx client."""
        with patch('app.providers.custom_multimodal.httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client
            provider = CustomMultimodalProvider(
                api_key="test-key",
                base_url="https://api.example.com/v1",
                model_id="custom-model",
            )
            provider.client = mock_client
            return provider

    def test_capability(self, provider):
        """Test capability property returns correct structure."""
        cap = provider.capability
        assert cap.provider_name == "custom"
        assert cap.model_id == "custom-model"
        assert cap.source == "custom"
        assert "text" in cap.supported_modalities
        assert "image" in cap.supported_modalities
        assert cap.supports_structured_output is False
        assert cap.supports_streaming is False
        assert "en" in cap.supported_languages
        assert cap.max_context_tokens == 128_000

    def test_detect_language_hindi(self, provider):
        """Test Hindi language detection."""
        text = "यह हिंदी में है"
        lang = provider._detect_language(text)
        assert lang == "hi"

    def test_detect_language_bengali(self, provider):
        """Test Bengali language detection."""
        text = "এটি বাংলা ভাষা"
        lang = provider._detect_language(text)
        assert lang == "bn"

    def test_detect_language_english(self, provider):
        """Test English default language detection."""
        text = "This is English text"
        lang = provider._detect_language(text)
        assert lang == "en"

    def test_extract_json_markdown_fence(self, provider):
        """Test JSON extraction from markdown code fence."""
        text = 'Here is the result:\n```json\n{"scores": {"engagement_score": 0.8}}\n```'
        result = provider._extract_json(text)
        assert result["scores"]["engagement_score"] == 0.8

    def test_extract_json_raw_json(self, provider):
        """Test JSON extraction from raw JSON object."""
        text = '{"scores": {"engagement_score": 0.9}}'
        result = provider._extract_json(text)
        assert result["scores"]["engagement_score"] == 0.9

    def test_extract_json_no_valid_json(self, provider):
        """Test that invalid text raises ValueError."""
        with pytest.raises(ValueError, match="No valid JSON found"):
            provider._extract_json("This is not JSON at all")

    def test_validate_and_repair_valid(self, provider):
        """Test validation of valid extracted data."""
        request = EvaluationRequest(
            candidate_id="cand_123",
            transcript="This is a test transcript for evaluation",
            keyframes=[],
            content_profile="general",
        )
        raw_data = {
            "scores": {
                "engagement_score": 0.8,
                "clarity_score": 0.9,
                "completeness_score": 0.7,
                "viral_potential_score": 0.6,
                "informational_value_score": 0.8,
                "entertainment_value_score": 0.5,
                "production_quality_score": 0.9,
                "audience_match_score": 0.7,
            },
            "clip_boundaries": {
                "start_time": 10.0,
                "end_time": 45.0,
                "rationale": "Good clip boundaries",
            },
            "overall_rationale": "Strong candidate with good engagement",
            "confidence": 0.85,
        }
        result = provider._validate_and_repair(raw_data, request)
        assert result.candidate_id == "cand_123"
        assert result.scores.engagement_score == 0.8
        assert result.clip_boundaries.start_time == 10.0
        assert result.clip_boundaries.end_time == 45.0

    def test_validate_and_repair_missing_score(self, provider):
        """Test that missing score dimension raises ValueError."""
        request = EvaluationRequest(
            candidate_id="cand_123",
            transcript="This is a test transcript for evaluation",
            keyframes=[],
            content_profile="general",
        )
        raw_data = {
            "scores": {
                "engagement_score": 0.8,
                # Missing other 7 dimensions
            },
            "clip_boundaries": {
                "start_time": 10.0,
                "end_time": 45.0,
                "rationale": "Good clip boundaries",
            },
            "overall_rationale": "Strong candidate",
            "confidence": 0.85,
        }
        with pytest.raises(ValueError, match="Schema validation failed"):
            provider._validate_and_repair(raw_data, request)

    def test_validate_and_repair_end_before_start(self, provider):
        """Test that end_time <= start_time raises ValueError."""
        request = EvaluationRequest(
            candidate_id="cand_123",
            transcript="This is a test transcript for evaluation",
            keyframes=[],
            content_profile="general",
        )
        raw_data = {
            "scores": {
                "engagement_score": 0.8,
                "clarity_score": 0.9,
                "completeness_score": 0.7,
                "viral_potential_score": 0.6,
                "informational_value_score": 0.8,
                "entertainment_value_score": 0.5,
                "production_quality_score": 0.9,
                "audience_match_score": 0.7,
            },
            "clip_boundaries": {
                "start_time": 45.0,
                "end_time": 10.0,
                "rationale": "Invalid boundaries",
            },
            "overall_rationale": "Strong candidate",
            "confidence": 0.85,
        }
        with pytest.raises(ValueError, match="end_time must be greater"):
            provider._validate_and_repair(raw_data, request)

    def test_validate_and_repair_score_out_of_range(self, provider):
        """Test that score > 1 raises ValueError."""
        request = EvaluationRequest(
            candidate_id="cand_123",
            transcript="This is a test transcript for evaluation",
            keyframes=[],
            content_profile="general",
        )
        raw_data = {
            "scores": {
                "engagement_score": 1.5,
                "clarity_score": 0.9,
                "completeness_score": 0.7,
                "viral_potential_score": 0.6,
                "informational_value_score": 0.8,
                "entertainment_value_score": 0.5,
                "production_quality_score": 0.9,
                "audience_match_score": 0.7,
            },
            "clip_boundaries": {
                "start_time": 10.0,
                "end_time": 45.0,
                "rationale": "Good clip boundaries",
            },
            "overall_rationale": "Strong candidate",
            "confidence": 0.85,
        }
        with pytest.raises(ValueError, match="Schema validation failed"):
            provider._validate_and_repair(raw_data, request)

    def test_language_not_supported(self, provider):
        """Test that non-English language raises CapabilityError."""
        request = EvaluationRequest(
            candidate_id="cand_123",
            transcript="यह हिंदी में है",
            keyframes=[],
            content_profile="general",
        )
        with pytest.raises(CapabilityError, match="not supported"):
            # Need to call evaluate through asyncio, but we can test the language check path
            import asyncio
            asyncio.run(provider.evaluate(request))

    def test_create_custom_provider_with_key(self):
        """Test factory function creates provider when API key is set."""
        class MockSettings:
            CUSTOM_API_KEY = "test-key"
            CUSTOM_API_ENDPOINT = "https://api.example.com/v1"
            CUSTOM_MODEL_ID = "custom-model"
            CUSTOM_API_TIMEOUT_SECONDS = 60
            CUSTOM_API_MAX_RETRIES = 3

        provider = create_custom_provider(MockSettings())
        assert provider is not None
        assert provider.api_key == "test-key"
        assert provider.model_id == "custom-model"

    def test_create_custom_provider_without_key(self):
        """Test factory function returns None when no API key."""
        class MockSettings:
            CUSTOM_API_KEY = None

        provider = create_custom_provider(MockSettings())
        assert provider is None

    def test_init_without_api_key_raises(self):
        """Test that init without API key raises ValueError."""
        with pytest.raises(ValueError, match="CUSTOM_API_KEY required"):
            CustomMultimodalProvider(api_key=None, base_url=None, model_id=None)

    def test_health_check_failure(self, provider):
        """Test health check returns False on error."""
        import asyncio
        provider.client.get.side_effect = Exception("Connection error")
        result = asyncio.run(provider.health_check())
        assert result is False
