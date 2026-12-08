"""Unit tests for Azure OpenAI multimodal provider."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import base64

from app.providers.azure_openai_multimodal import AzureOpenAIMultimodalProvider
from app.providers.base import CapabilityError, EvaluationRequest, KeyframeInput


class TestAzureOpenAIMultimodalProvider:
    """Tests for AzureOpenAIMultimodalProvider."""

    @pytest.fixture
    def provider(self):
        """Create a provider instance with mocked client."""
        with patch('app.providers.azure_openai_multimodal.AsyncAzureOpenAI') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client
            provider = AzureOpenAIMultimodalProvider(
                endpoint="https://test.openai.azure.com",
                deployment_name="gpt-4o-mini-deployment",
                api_key="test-key",
            )
            provider.client = mock_client
            return provider

    @pytest.fixture
    def provider_entra(self):
        """Create a provider instance with Entra ID auth (no api_key)."""
        with patch('app.providers.azure_openai_multimodal.AsyncAzureOpenAI') as mock_client_class:
            with patch('app.providers.azure_openai_multimodal.DefaultAzureCredential'):
                with patch('app.providers.azure_openai_multimodal.get_bearer_token_provider'):
                    mock_client = MagicMock()
                    mock_client_class.return_value = mock_client
                    provider = AzureOpenAIMultimodalProvider(
                        endpoint="https://test.openai.azure.com",
                        deployment_name="gpt-4o-mini-deployment",
                    )
                    provider.client = mock_client
                    return provider

    def test_capability(self, provider):
        """Test capability property returns correct structure with source=azure."""
        cap = provider.capability
        assert cap.provider_name == "azure_openai"
        assert cap.model_id == "gpt-4o-mini"
        assert cap.source == "azure"
        assert "image" in cap.supported_modalities
        assert "text" in cap.supported_modalities
        assert "video" not in cap.supported_modalities
        assert cap.supports_structured_output is True
        assert "hi" in cap.supported_languages
        assert "bn" in cap.supported_languages
        assert cap.cost_per_1m_input_usd == 0.15
        assert cap.cost_per_1m_output_usd == 0.60

    def test_capability_entra(self, provider_entra):
        """Test capability with Entra ID auth."""
        cap = provider_entra.capability
        assert cap.source == "azure"
        assert cap.provider_name == "azure_openai"

    def test_detect_language_hindi(self, provider):
        """Test Hindi language detection."""
        text = "यह हिंदी में है"
        lang = provider._detect_language(text)
        assert lang == "hi"

    def test_detect_language_english_default(self, provider):
        """Test English default for non-Indic scripts."""
        text = "This is English text"
        lang = provider._detect_language(text)
        assert lang == "en"

    def test_build_response_schema(self, provider):
        """Test response schema structure for strict JSON schema."""
        schema = provider._response_schema
        assert schema["type"] == "json_schema"
        assert schema["json_schema"]["name"] == "evaluation_result"
        assert schema["json_schema"]["strict"] is True
        required = schema["json_schema"]["schema"]["required"]
        assert "scores" in required
        assert "clip_boundaries" in required
        assert "overall_rationale" in required
        assert "confidence" in required

    def test_build_prompt(self, provider):
        """Test prompt generation for different profiles."""
        transcript = "Test transcript content"
        
        prompt = provider._build_prompt(transcript, "podcast")
        assert "podcast" in prompt.lower()
        
        prompt = provider._build_prompt(transcript, "educational")
        assert "educational" in prompt.lower()
        
        prompt = provider._build_prompt(transcript, "gaming")
        assert "gaming" in prompt.lower()
        
        prompt = provider._build_prompt(transcript, "entertainment")
        assert "entertainment" in prompt.lower()

    @pytest.mark.asyncio
    async def test_health_check_success(self, provider):
        """Test health check returns True when API accessible."""
        mock_model = MagicMock()
        mock_model.id = "gpt-4o-mini-deployment"
        provider.client.models.list = AsyncMock(return_value=[mock_model])
        
        result = await provider.health_check()
        assert result is True

    @pytest.mark.asyncio
    async def test_health_check_failure(self, provider):
        """Test health check returns False on error."""
        provider.client.models.list = AsyncMock(side_effect=Exception("API error"))
        
        result = await provider.health_check()
        assert result is False

    def test_prepare_content_data_uri(self, provider):
        """Test preparing content from data URIs."""
        keyframes = [
            KeyframeInput(
                uri="data:image/jpeg;base64,dGVzdA==",
                mime_type="image/jpeg",
                timestamp_ms=5000,
            ),
        ]
        
        content = provider._prepare_content(keyframes)
        assert len(content) == 1
        assert content[0]["type"] == "image_url"
        assert content[0]["image_url"]["url"] == "data:image/jpeg;base64,dGVzdA=="
        assert content[0]["image_url"]["detail"] == "high"

    def test_prepare_content_https_url(self, provider):
        """Test preparing content from HTTPS URLs."""
        keyframes = [
            KeyframeInput(
                uri="https://example.com/frame.jpg",
                mime_type="image/jpeg",
                timestamp_ms=5000,
            ),
        ]
        
        content = provider._prepare_content(keyframes)
        assert len(content) == 1
        assert content[0]["type"] == "image_url"
        assert content[0]["image_url"]["url"] == "https://example.com/frame.jpg"

    def test_prepare_content_local_file(self, provider, tmp_path):
        """Test preparing content from local files."""
        test_file = tmp_path / "test.jpg"
        test_file.write_bytes(b"fake image data")
        
        keyframes = [
            KeyframeInput(
                uri=str(test_file),
                mime_type="image/jpeg",
                timestamp_ms=5000,
            ),
        ]
        
        content = provider._prepare_content(keyframes)
        assert len(content) == 1
        assert content[0]["type"] == "image_url"
        assert content[0]["image_url"]["url"].startswith("data:image/jpeg;base64,")

    def test_prepare_content_local_file_not_found(self, provider):
        """Test preparing content from non-existent local file raises error."""
        keyframes = [
            KeyframeInput(
                uri="/nonexistent/file.jpg",
                mime_type="image/jpeg",
                timestamp_ms=5000,
            ),
        ]
        
        with pytest.raises(ValueError, match="Keyframe file not found"):
            provider._prepare_content(keyframes)

    def test_prepare_content_max_keyframes(self, provider):
        """Test that only MAX_KEYFRAMES keyframes are processed."""
        keyframes = [
            KeyframeInput(
                uri=f"data:image/jpeg;base64,{base64.b64encode(f'frame{i}'.encode()).decode()}",
                mime_type="image/jpeg",
                timestamp_ms=i * 1000,
            )
            for i in range(10)  # More than MAX_KEYFRAMES (5)
        ]
        
        content = provider._prepare_content(keyframes)
        assert len(content) == 5  # MAX_KEYFRAMES

    @pytest.mark.asyncio
    async def test_evaluate_language_not_supported(self, provider):
        """Test evaluate raises CapabilityError for unsupported language."""
        request = EvaluationRequest(
            candidate_id="test",
            transcript="Test transcript",
            keyframes=[],
            content_profile="general",
        )
        
        provider._detect_language = MagicMock(return_value="xx")  # Unsupported language
        
        with pytest.raises(CapabilityError, match="Language 'xx' not supported"):
            await provider.evaluate(request)

    @pytest.mark.asyncio
    async def test_evaluate_structured_output(self, provider):
        """Test evaluate returns structured EvaluationResult."""
        from app.providers.base import EvaluationScores, ClipBoundaries
        
        mock_response = MagicMock()
        mock_response.output_text = '{"scores": {"engagement_score": 0.8, "clarity_score": 0.9, "completeness_score": 0.7, "viral_potential_score": 0.6, "informational_value_score": 0.8, "entertainment_value_score": 0.5, "production_quality_score": 0.9, "audience_match_score": 0.7}, "clip_boundaries": {"start_time": 10.0, "end_time": 45.0, "rationale": "Good clip"}, "overall_rationale": "Strong candidate", "confidence": 0.85}'
        mock_response.usage = MagicMock()
        mock_response.usage.input_tokens = 1000
        mock_response.usage.output_tokens = 200
        
        provider.client.responses.create = AsyncMock(return_value=mock_response)
        
        request = EvaluationRequest(
            candidate_id="cand_123",
            transcript="Test transcript",
            keyframes=[],
            content_profile="podcast",
        )
        
        result = await provider.evaluate(request)
        
        assert result.candidate_id == "cand_123"
        assert isinstance(result.scores, EvaluationScores)
        assert isinstance(result.clip_boundaries, ClipBoundaries)
        assert result.model_id == "azure/gpt-4o-mini"  # Source prefix
        assert result.input_tokens == 1000
        assert result.output_tokens == 200

    @pytest.mark.asyncio
    async def test_evaluate_invalid_json_response(self, provider):
        """Test evaluate handles invalid JSON response."""
        from app.providers.base import EvaluationRequest
        
        mock_response = MagicMock()
        mock_response.output_text = "not valid json"
        mock_response.usage = MagicMock()
        mock_response.usage.input_tokens = 100
        mock_response.usage.output_tokens = 50
        
        provider.client.responses.create = AsyncMock(return_value=mock_response)
        
        request = EvaluationRequest(
            candidate_id="cand_123",
            transcript="Test transcript",
            keyframes=[],
            content_profile="general",
        )
        
        with pytest.raises(ValueError, match="Failed to parse Azure OpenAI response"):
            await provider.evaluate(request)