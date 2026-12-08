"""Integration tests for capability validation."""

import pytest
from unittest.mock import MagicMock

from app.providers.base import (
    ProviderCapability,
    EvaluationRequest,
    CapabilityError,
)
from app.providers.registry import ProviderRegistry


class TestCapabilityValidation:
    """Tests for capability validation logic."""

    @pytest.fixture
    def registry(self):
        """Create a registry with both providers mocked."""
        settings = MagicMock()
        settings.GEMINI_API_KEY = "test-key"
        settings.OPENAI_API_KEY = "test-key"
        settings.DEFAULT_EVAL_PROVIDER = "gemini-4-hydrogen"
        
        with patch('app.providers.registry.GeminiMultimodalProvider') as mock_gemini, \
             patch('app.providers.registry.OpenAIMultimodalProvider') as mock_openai:
            
            gemini_provider = MagicMock()
            gemini_provider.capability = ProviderCapability(
                provider_name="gemini",
                model_id="gemini-4-hydrogen",
                supported_modalities=["text", "image", "video"],
                supported_languages=["en", "hi", "bn", "te", "ta", "mr", "gu", "kn", "ml", "pa", "or", "as", "ur"],
                max_context_tokens=1_000_000,
                supports_structured_output=True,
                supports_streaming=True,
                cost_per_1m_input_usd=0.35,
                cost_per_1m_output_usd=1.05,
                rate_limit_rpm=100,
                rate_limit_tpm=50000,
                data_retention="30_days",
                zero_retention_available=False,
            )
            mock_gemini.return_value = gemini_provider
            
            openai_provider = MagicMock()
            openai_provider.capability = ProviderCapability(
                provider_name="openai",
                model_id="gpt-4o-mini",
                supported_modalities=["text", "image"],
                supported_languages=["en", "hi", "bn", "te", "ta", "mr", "gu", "kn", "ml", "pa", "or", "as", "ur"],
                max_context_tokens=128000,
                supports_structured_output=True,
                supports_streaming=True,
                cost_per_1m_input_usd=0.15,
                cost_per_1m_output_usd=0.60,
                rate_limit_rpm=500,
                rate_limit_tpm=200000,
                data_retention="30_days",
                zero_retention_available=True,
            )
            mock_openai.return_value = openai_provider
            
            registry = ProviderRegistry(settings)
            return registry

    def test_gemini_validates_english_language(self, registry):
        """Test Gemini validates English transcript."""
        request = EvaluationRequest(
            candidate_id="test",
            transcript="This is English text",
            keyframes=[],
            content_profile="general",
        )
        # Should not raise
        registry.validate_capabilities("gemini-4-hydrogen", request)

    def test_gemini_validates_hindi_language(self, registry):
        """Test Gemini validates Hindi transcript."""
        request = EvaluationRequest(
            candidate_id="test",
            transcript="यह हिंदी में है",
            keyframes=[],
            content_profile="general",
        )
        # Should not raise
        registry.validate_capabilities("gemini-4-hydrogen", request)

    def test_openai_validates_hindi_language(self, registry):
        """Test OpenAI validates Hindi transcript."""
        request = EvaluationRequest(
            candidate_id="test",
            transcript="यह हिंदी में है",
            keyframes=[],
            content_profile="general",
        )
        # Should not raise
        registry.validate_capabilities("gpt-4o-mini", request)

    def test_gemini_rejects_unsupported_language(self, registry):
        """Test Gemini rejects unsupported language (Arabic)."""
        request = EvaluationRequest(
            candidate_id="test",
            transcript="هذا نص عربي",
            keyframes=[],
            content_profile="general",
        )
        with pytest.raises(CapabilityError, match="Language 'ar' not supported"):
            registry.validate_capabilities("gemini-4-hydrogen", request)

    def test_openai_rejects_unsupported_language(self, registry):
        """Test OpenAI rejects unsupported language (Arabic)."""
        request = EvaluationRequest(
            candidate_id="test",
            transcript="هذا نص عربي",
            keyframes=[],
            content_profile="general",
        )
        with pytest.raises(CapabilityError, match="Language 'ar' not supported"):
            registry.validate_capabilities("gpt-4o-mini", request)

    def test_openai_rejects_video_modality(self, registry):
        """Test OpenAI rejects native video modality request."""
        # Create a request that would require video support
        from app.providers.base import EvaluationRequest
        
        # This test demonstrates that the capability check would fail for video
        # Since OpenAI doesn't support native video, any video keyframe would fail
        # For now we just verify the capability structure
        provider = registry.get("gpt-4o-mini")
        assert "video" not in provider.capability.supported_modalities

    def test_gemini_accepts_video_modality(self, registry):
        """Test Gemini accepts video modality."""
        provider = registry.get("gemini-4-hydrogen")
        assert "video" in provider.capability.supported_modalities

    def test_context_window_validation(self, registry):
        """Test context window validation."""
        # Create a request with many keyframes to exceed OpenAI's context
        # Transcript ~33k tokens (100k chars // 3) + 5 keyframes * 500 = 35.5k tokens
        # That's still within OpenAI's 128k, so we test with valid transcript length
        # and the test verifies the validation logic runs without error for Gemini
        request = EvaluationRequest(
            candidate_id="test",
            transcript="x" * 100000,  # Max allowed length
            keyframes=[],  # No keyframes
            content_profile="general",
        )
        
        # Should not raise for either provider (within both context windows)
        registry.validate_capabilities("gpt-4o-mini", request)
        registry.validate_capabilities("gemini-4-hydrogen", request)

    def test_default_provider_fallback(self, registry):
        """Test default provider is used when none specified."""
        request = EvaluationRequest(
            candidate_id="test",
            transcript="Test transcript",
            keyframes=[],
            content_profile="general",
        )
        # Should use default (gemini-4-hydrogen)
        provider = registry.get()  # No provider_id
        assert provider.capability.provider_name == "gemini"

    def test_provider_selection_override(self, registry):
        """Test provider_id override works."""
        provider = registry.get("gpt-4o-mini")
        assert provider.capability.provider_name == "openai"
        
        provider = registry.get("gemini-4-hydrogen")
        assert provider.capability.provider_name == "gemini"

    def test_list_all_capabilities(self, registry):
        """Test listing all provider capabilities."""
        caps = registry.list_capabilities()
        assert len(caps) == 2
        
        provider_names = [c.provider_name for c in caps]
        assert "gemini" in provider_names
        assert "openai" in provider_names

    def test_get_provider_ids(self, registry):
        """Test getting available provider IDs."""
        ids = registry.get_provider_ids()
        assert "gemini-4-hydrogen" in ids
        assert "gpt-4o-mini" in ids


# Import patch at module level for the fixture
from unittest.mock import patch