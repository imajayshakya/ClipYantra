"""Unit tests for Gemini multimodal provider."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import base64

from app.providers.gemini_multimodal import GeminiMultimodalProvider
from app.providers.base import CapabilityError, EvaluationRequest, KeyframeInput


class TestGeminiMultimodalProvider:
    """Tests for GeminiMultimodalProvider."""

    @pytest.fixture
    def provider(self):
        """Create a provider instance with mocked client."""
        with patch('app.providers.gemini_multimodal.genai.Client') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client
            provider = GeminiMultimodalProvider(api_key="test-key")
            provider.client = mock_client
            return provider

    def test_capability(self, provider):
        """Test capability property returns correct structure."""
        cap = provider.capability
        assert cap.provider_name == "gemini"
        assert cap.model_id == "gemini-4-hydrogen"
        assert "video" in cap.supported_modalities
        assert "text" in cap.supported_modalities
        assert "image" in cap.supported_modalities
        assert cap.supports_structured_output is True
        assert "hi" in cap.supported_languages
        assert "bn" in cap.supported_languages
        assert "te" in cap.supported_languages
        assert "ta" in cap.supported_languages
        assert cap.cost_per_1m_input_usd == 0.35
        assert cap.cost_per_1m_output_usd == 1.05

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

    def test_detect_language_telugu(self, provider):
        """Test Telugu language detection."""
        text = "ఇది తెలుగు భాష"
        lang = provider._detect_language(text)
        assert lang == "te"

    def test_detect_language_tamil(self, provider):
        """Test Tamil language detection."""
        text = "இது தமிழ் மொழி"
        lang = provider._detect_language(text)
        assert lang == "ta"

    def test_detect_language_gujarati(self, provider):
        """Test Gujarati language detection."""
        text = "આ ગુજરાતી ભાષા"
        lang = provider._detect_language(text)
        assert lang == "gu"

    def test_detect_language_kannada(self, provider):
        """Test Kannada language detection."""
        text = "ಇದು ಕನ್ನಡ ಭಾಷೆ"
        lang = provider._detect_language(text)
        assert lang == "kn"

    def test_detect_language_malayalam(self, provider):
        """Test Malayalam language detection."""
        text = "ഇത് മലയാളം ഭാഷ"
        lang = provider._detect_language(text)
        assert lang == "ml"

    def test_detect_language_punjabi(self, provider):
        """Test Punjabi language detection."""
        text = "ਇਹ ਪੰਜਾਬੀ ਭਾਸ਼ਾ"
        lang = provider._detect_language(text)
        assert lang == "pa"

    def test_detect_language_odia(self, provider):
        """Test Odia language detection."""
        text = "ଏହା ଓଡ଼ିଆ ଭାଷା"
        lang = provider._detect_language(text)
        assert lang == "or"

    def test_detect_language_english_default(self, provider):
        """Test English default for non-Indic scripts."""
        text = "This is English text"
        lang = provider._detect_language(text)
        assert lang == "en"

    def test_build_response_schema(self, provider):
        """Test response schema structure."""
        schema = provider._response_schema
        assert schema["type"] == "json_schema"
        assert schema["json_schema"]["name"] == "evaluation_result"
        assert schema["json_schema"]["strict"] is True
        # Check required fields
        required = schema["json_schema"]["schema"]["required"]
        assert "scores" in required
        assert "clip_boundaries" in required
        assert "overall_rationale" in required
        assert "confidence" in required

    def test_build_prompt(self, provider):
        """Test prompt generation for different profiles."""
        transcript = "Test transcript content"
        
        # Test podcast profile
        prompt = provider._build_prompt(transcript, "podcast")
        assert "podcast" in prompt.lower()
        assert "speaker clarity" in prompt.lower()
        
        # Test educational profile
        prompt = provider._build_prompt(transcript, "educational")
        assert "educational" in prompt.lower()
        assert "informational density" in prompt.lower()
        
        # Test gaming profile
        prompt = provider._build_prompt(transcript, "gaming")
        assert "gaming" in prompt.lower()
        assert "entertainment" in prompt.lower()
        
        # Test entertainment profile
        prompt = provider._build_prompt(transcript, "entertainment")
        assert "entertainment" in prompt.lower()
        assert "humor" in prompt.lower()

    @pytest.mark.asyncio
    async def test_health_check_success(self, provider):
        """Test health check returns True when API accessible."""
        mock_model = MagicMock()
        mock_model.name = "gemini-4-hydrogen"
        provider.client.models.list.return_value = [mock_model]
        
        result = await provider.health_check()
        assert result is True

    @pytest.mark.asyncio
    async def test_health_check_failure(self, provider):
        """Test health check returns False on error."""
        provider.client.models.list.side_effect = Exception("API error")
        
        result = await provider.health_check()
        assert result is False

    def test_prepare_content_data_uri(self, provider):
        """Test preparing content from data URIs."""
        # Use valid base64: "test" -> "dGVzdA=="
        keyframes = [
            KeyframeInput(
                uri="data:image/jpeg;base64,dGVzdA==",
                mime_type="image/jpeg",
                timestamp_ms=5000,
            ),
        ]
        
        content = provider._prepare_content(keyframes)
        assert len(content) == 1
        # google-genai Part objects have inline_data attribute
        assert content[0].inline_data.mime_type == "image/jpeg"
        # The data should be base64 decoded bytes
        assert content[0].inline_data.data == base64.b64decode("dGVzdA==")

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
        assert content[0].file_data.file_uri == "https://example.com/frame.jpg"
        assert content[0].file_data.mime_type == "image/jpeg"

    def test_prepare_content_local_file(self, provider, tmp_path):
        """Test preparing content from local files."""
        # Create a temp file
        test_file = tmp_path / "test.jpg"
        test_file.write_bytes(b"fake image data")
        
        # Mock the file upload
        mock_uploaded = MagicMock()
        mock_uploaded.state = "ACTIVE"
        mock_uploaded.uri = "file://uploaded/test.jpg"
        mock_uploaded.mime_type = "image/jpeg"
        
        provider.client.files.upload.return_value = mock_uploaded
        provider.client.files.get.return_value = mock_uploaded
        
        keyframes = [
            KeyframeInput(
                uri=str(test_file),
                mime_type="image/jpeg",
                timestamp_ms=5000,
            ),
        ]
        
        content = provider._prepare_content(keyframes)
        assert len(content) == 1
        assert content[0].file_data.file_uri == "file://uploaded/test.jpg"
        assert content[0].file_data.mime_type == "image/jpeg"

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

    @pytest.mark.asyncio
    async def test_evaluate_language_not_supported(self, provider):
        """Test evaluate raises CapabilityError for unsupported language."""
        from app.providers.base import EvaluationRequest
        
        # Use a transcript that would be detected as English, but mock _detect_language 
        # to return a language not in the supported list
        request = EvaluationRequest(
            candidate_id="test",
            transcript="Test transcript",
            keyframes=[],
            content_profile="general",
        )
        
        # Mock _detect_language to return an unsupported language
        provider._detect_language = MagicMock(return_value="xx")  # Unsupported language
        
        with pytest.raises(CapabilityError, match="Language 'xx' not supported"):
            await provider.evaluate(request)

    @pytest.mark.asyncio
    async def test_evaluate_structured_output(self, provider):
        """Test evaluate returns structured EvaluationResult."""
        from app.providers.base import EvaluationRequest, EvaluationScores, ClipBoundaries
        
        # Mock the generate_content response
        mock_response = MagicMock()
        mock_response.text = '{"scores": {"engagement_score": 0.8, "clarity_score": 0.9, "completeness_score": 0.7, "viral_potential_score": 0.6, "informational_value_score": 0.8, "entertainment_value_score": 0.5, "production_quality_score": 0.9, "audience_match_score": 0.7}, "clip_boundaries": {"start_time": 10.0, "end_time": 45.0, "rationale": "Good clip"}, "overall_rationale": "Strong candidate", "confidence": 0.85}'
        mock_response.usage_metadata = MagicMock()
        mock_response.usage_metadata.prompt_token_count = 1000
        mock_response.usage_metadata.candidates_token_count = 200
        
        # Mock the aio models path
        provider.client.aio = MagicMock()
        provider.client.aio.models.generate_content = AsyncMock(return_value=mock_response)
        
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
        assert result.model_id == "gemini-4-hydrogen"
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
        
        # Mock the aio models path
        provider.client.aio = MagicMock()
        provider.client.aio.models.generate_content = AsyncMock(return_value=mock_response)
        
        request = EvaluationRequest(
            candidate_id="cand_123",
            transcript="Test transcript",
            keyframes=[],
            content_profile="general",
        )
        
        with pytest.raises(ValueError, match="Failed to parse Gemini response"):
            await provider.evaluate(request)