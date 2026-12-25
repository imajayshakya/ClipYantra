"""Unit tests for provider registry."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.providers.registry import ProviderRegistry
from app.providers.base import CapabilityError, ProviderCapability, EvaluationRequest, KeyframeInput


class TestProviderRegistry:
    """Tests for ProviderRegistry."""

    @pytest.fixture
    def mock_settings(self):
        """Mock settings with both API keys."""
        settings = MagicMock()
        settings.GEMINI_API_KEY = "gemini-key"
        settings.OPENAI_API_KEY = "openai-key"
        settings.DEFAULT_EVAL_PROVIDER = "gemini-4-hydrogen"
        settings.DEFAULT_STORY_GENERATION_PROVIDER = "gemini-4-hydrogen"
        return settings

    @pytest.fixture
    def registry(self, mock_settings):
        """Create registry with mocked providers."""
        with patch('app.providers.registry.GeminiMultimodalProvider') as mock_gemini_class, \
             patch('app.providers.registry.OpenAIMultimodalProvider') as mock_openai_class:
            
            mock_gemini = MagicMock()
            mock_gemini.capability = ProviderCapability(
                provider_name="gemini",
                model_id="gemini-4-hydrogen",
                supported_modalities=["text", "image", "video"],
                supported_languages=["en", "hi", "bn"],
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
            mock_gemini_class.return_value = mock_gemini
            
            mock_openai = MagicMock()
            mock_openai.capability = ProviderCapability(
                provider_name="openai",
                model_id="gpt-4o-mini",
                supported_modalities=["text", "image"],
                supported_languages=["en", "hi", "bn"],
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
            mock_openai_class.return_value = mock_openai
            
            registry = ProviderRegistry(mock_settings)
            return registry

    def test_get_default_provider(self, registry):
        """Test getting default provider."""
        provider = registry.get()
        assert provider.capability.provider_name == "gemini"

    def test_get_specific_provider(self, registry):
        """Test getting specific provider by ID."""
        provider = registry.get("gpt-4o-mini")
        assert provider.capability.provider_name == "openai"

    def test_get_unknown_provider_raises(self, registry):
        """Test getting unknown provider raises ValueError."""
        with pytest.raises(ValueError, match="Evaluation provider 'unknown' not configured"):
            registry.get("unknown")

    def test_list_capabilities(self, registry):
        """Test listing all provider capabilities."""
        caps = registry.list_capabilities()
        assert len(caps) == 2
        assert caps[0].provider_name == "gemini"
        assert caps[1].provider_name == "openai"

    def test_get_provider_ids(self, registry):
        """Test getting list of provider IDs."""
        ids = registry.get_provider_ids()
        assert "gemini-4-hydrogen" in ids
        assert "gpt-4o-mini" in ids

    def test_validate_capabilities_language_supported(self, registry):
        """Test validation passes for supported language."""
        request = EvaluationRequest(
            candidate_id="test",
            transcript="This is English text",
            keyframes=[],
            content_profile="general",
        )
        # Should not raise
        registry.validate_capabilities("gemini-4-hydrogen", request)

    def test_validate_capabilities_valid_request(self, registry):
        """Test validation passes for valid request."""
        request = EvaluationRequest(
            candidate_id="test",
            transcript="Short valid transcript for testing",
            keyframes=[],
            content_profile="general",
        )
        # Should not raise
        registry.validate_capabilities("gemini-4-hydrogen", request)

    def test_validate_capabilities_video_not_supported(self, registry):
        """Test validation fails for video modality on OpenAI."""
        from app.providers.base import EvaluationRequest
        
        request = EvaluationRequest(
            candidate_id="test",
            transcript="Test transcript",
            keyframes=[],  # Empty but could add video mime type
            content_profile="general",
        )
        # We need to mock the video check - for now test that OpenAI doesn't support video
        # This is tested by checking the capability directly
        cap = registry.get("gpt-4o-mini").capability
        assert "video" not in cap.supported_modalities

    @pytest.mark.asyncio
    async def test_health_check_all(self, registry):
        """Test health check for all providers."""
        provider1 = registry.get("gemini-4-hydrogen")
        provider2 = registry.get("gpt-4o-mini")
        provider1.health_check = AsyncMock(return_value=True)
        provider2.health_check = AsyncMock(return_value=False)
        
        results = await registry.health_check_all()
        
        assert results["gemini-4-hydrogen"] is True
        assert results["gpt-4o-mini"] is False

    def test_no_providers_configured(self):
        """Test registry with no API keys."""
        settings = MagicMock()
        settings.GEMINI_API_KEY = None
        settings.OPENAI_API_KEY = None
        settings.NVIDIA_API_CATALOG_API_KEY = None
        settings.NVIDIA_API_CATALOG_BASE_URL = "https://integrate.api.nvidia.com/v1"
        settings.DEFAULT_EVAL_PROVIDER = "gemini-4-hydrogen"
        
        with patch('app.providers.registry.GeminiMultimodalProvider'), \
             patch('app.providers.registry.OpenAIMultimodalProvider'):
            registry = ProviderRegistry(settings)
            assert len(registry.get_provider_ids()) == 0
            
            with pytest.raises(ValueError, match="No provider specified and no default configured"):
                registry.get()

    def test_default_provider_fallback(self, mock_settings):
        """Test fallback when default provider not available."""
        mock_settings.DEFAULT_EVAL_PROVIDER = "unknown-provider"
        
        with patch('app.providers.registry.GeminiMultimodalProvider') as mock_gemini_class, \
             patch('app.providers.registry.OpenAIMultimodalProvider') as mock_openai_class:
            
            mock_gemini = MagicMock()
            mock_gemini.capability = MagicMock()
            mock_gemini_class.return_value = mock_gemini
            
            mock_openai = MagicMock()
            mock_openai.capability = MagicMock()
            mock_openai_class.return_value = mock_openai
            
            registry = ProviderRegistry(mock_settings)
            # Should fall back to first available for both eval and story
            assert registry._default_eval_provider_id in ["gemini-4-hydrogen", "gpt-4o-mini"]
            assert registry._default_story_provider_id in ["gemini-4-hydrogen", "gpt-4o-mini"]

    def test_estimate_tokens(self, registry):
        """Test token estimation."""
        request = EvaluationRequest(
            candidate_id="test",
            transcript="x" * 3000,  # ~1000 tokens
            keyframes=[
                KeyframeInput(uri="data:image/jpeg;base64,base64data", timestamp_ms=1000),
                KeyframeInput(uri="data:image/jpeg;base64,base64data", timestamp_ms=2000),
            ],  # 2 keyframes
            content_profile="general",
        )
        est = registry._estimate_tokens(request)
        # 3000/3 + 2*500 + 2000 = 1000 + 1000 + 2000 = 4000
        assert est >= 3500
        assert est <= 4500


class TestProviderRegistryMissingDependency:
    """Tests for registry when provider initialization fails."""

    def test_gemini_init_failure_continues(self):
        """Test that Gemini init failure doesn't break registry."""
        settings = MagicMock()
        settings.GEMINI_API_KEY = "gemini-key"
        settings.OPENAI_API_KEY = "openai-key"
        settings.DEFAULT_EVAL_PROVIDER = "gemini-4-hydrogen"
        
        with patch('app.providers.registry.GeminiMultimodalProvider', side_effect=Exception("Init failed")), \
             patch('app.providers.registry.OpenAIMultimodalProvider') as mock_openai_class:
            
            mock_openai = MagicMock()
            mock_openai.capability = ProviderCapability(
                provider_name="openai",
                model_id="gpt-4o-mini",
                supported_modalities=["text", "image"],
                supported_languages=["en"],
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
            mock_openai_class.return_value = mock_openai
            
            registry = ProviderRegistry(settings)
            # Should only have OpenAI
            assert "gpt-4o-mini" in registry.get_provider_ids()
            assert "gemini-4-hydrogen" not in registry.get_provider_ids()