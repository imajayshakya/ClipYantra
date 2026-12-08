"""Unit tests for Vertex AI multimodal provider."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import base64

from app.providers.vertex_ai_multimodal import VertexAIMultimodalProvider
from app.providers.base import CapabilityError, EvaluationRequest, KeyframeInput


class TestVertexAIMultimodalProvider:
    """Tests for VertexAIMultimodalProvider."""

    @pytest.fixture
    def provider(self):
        """Create a provider instance with mocked Vertex AI."""
        with patch('app.providers.vertex_ai_multimodal.vertexai'):
            with patch('app.providers.vertex_ai_multimodal.GenerativeModel') as mock_model_class:
                with patch('app.providers.vertex_ai_multimodal.google_auth_default') as mock_auth:
                    mock_cred = MagicMock()
                    mock_auth.return_value = (mock_cred, "test-project")
                    
                    mock_model = MagicMock()
                    mock_model_class.return_value = mock_model
                    
                    provider = VertexAIMultimodalProvider(
                        project="test-project",
                        location="us-central1",
                    )
                    provider.model = mock_model
                    return provider

    @pytest.fixture
    def provider_with_sa(self):
        """Create a provider instance with service account credentials."""
        with patch('app.providers.vertex_ai_multimodal.vertexai'):
            with patch('app.providers.vertex_ai_multimodal.GenerativeModel') as mock_model_class:
                with patch('app.providers.vertex_ai_multimodal.google_auth_default') as mock_auth:
                    mock_cred = MagicMock()
                    mock_auth.return_value = (mock_cred, "test-project")
                    
                    mock_model = MagicMock()
                    mock_model_class.return_value = mock_model
                    
                    provider = VertexAIMultimodalProvider(
                        project="test-project",
                        location="us-central1",
                        credentials_path="/path/to/sa.json",
                    )
                    provider.model = mock_model
                    return provider

    def test_capability(self, provider):
        """Test capability property returns correct structure with source=vertex_ai."""
        cap = provider.capability
        assert cap.provider_name == "vertex_ai_gemini"
        assert cap.model_id == "gemini-4-hydrogen"
        assert cap.source == "vertex_ai"
        assert "image" in cap.supported_modalities
        assert "text" in cap.supported_modalities
        assert "video" in cap.supported_modalities  # Native video support
        assert cap.supports_structured_output is True
        assert "hi" in cap.supported_languages
        assert "bn" in cap.supported_languages
        assert cap.cost_per_1m_input_usd == 0.35
        assert cap.cost_per_1m_output_usd == 1.05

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
        """Test response schema structure."""
        schema = provider._response_schema
        assert schema["type"] == "object"
        required = schema["required"]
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
        mock_response = MagicMock()
        mock_response.text = "test response"
        provider.model.generate_content = MagicMock(return_value=mock_response)
        
        result = await provider.health_check()
        assert result is True

    @pytest.mark.asyncio
    async def test_health_check_failure(self, provider):
        """Test health check returns False on error."""
        provider.model.generate_content = MagicMock(side_effect=Exception("API error"))
        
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
        # Should be Part.from_data - check for mime_type and data attributes
        assert hasattr(content[0], 'mime_type')
        assert content[0].mime_type == "image/jpeg"

    def test_prepare_content_gcs_uri(self, provider):
        """Test preparing content from GCS URIs."""
        keyframes = [
            KeyframeInput(
                uri="gs://bucket/frame.jpg",
                mime_type="image/jpeg",
                timestamp_ms=5000,
            ),
        ]
        
        content = provider._prepare_content(keyframes)
        assert len(content) == 1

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
        mock_response.text = '{"scores": {"engagement_score": 0.8, "clarity_score": 0.9, "completeness_score": 0.7, "viral_potential_score": 0.6, "informational_value_score": 0.8, "entertainment_value_score": 0.5, "production_quality_score": 0.9, "audience_match_score": 0.7}, "clip_boundaries": {"start_time": 10.0, "end_time": 45.0, "rationale": "Good clip"}, "overall_rationale": "Strong candidate", "confidence": 0.85}'
        mock_response.usage_metadata = MagicMock()
        mock_response.usage_metadata.prompt_token_count = 1000
        mock_response.usage_metadata.candidates_token_count = 200
        
        provider.model.generate_content = MagicMock(return_value=mock_response)
        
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
        assert result.model_id == "vertex_ai/gemini-4-hydrogen"  # Source prefix
        assert result.input_tokens == 1000
        assert result.output_tokens == 200

    @pytest.mark.asyncio
    async def test_evaluate_invalid_json_response(self, provider):
        """Test evaluate handles invalid JSON response."""
        from app.providers.base import EvaluationRequest
        
        mock_response = MagicMock()
        mock_response.text = "not valid json"
        mock_response.usage_metadata = MagicMock()
        mock_response.usage_metadata.prompt_token_count = 100
        mock_response.usage_metadata.candidates_token_count = 50
        
        provider.model.generate_content = MagicMock(return_value=mock_response)
        
        request = EvaluationRequest(
            candidate_id="cand_123",
            transcript="Test transcript",
            keyframes=[],
            content_profile="general",
        )
        
        with pytest.raises(ValueError, match="Failed to parse Vertex AI response"):
            await provider.evaluate(request)