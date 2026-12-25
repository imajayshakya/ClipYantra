"""Provider registry for loading, routing, and capability validation."""

from typing import List, Optional, Dict, Any
from app.providers.base import (
    EvaluationProvider,
    ProviderCapability,
    EvaluationRequest,
    CapabilityError,
    StoryGenerationProvider,
    StoryGenerationCapability,
    StoryGenerationRequest,
    StoryGenerationResponse,
)
from app.providers.gemini_multimodal import GeminiMultimodalProvider
from app.providers.openai_multimodal import OpenAIMultimodalProvider
from app.providers.azure_openai_multimodal import AzureOpenAIMultimodalProvider
from app.providers.vertex_ai_multimodal import VertexAIMultimodalProvider
from app.providers.nvidia_api_catalog import NvidiaApiCatalogProvider, create_nvidia_provider
from app.providers.custom_multimodal import CustomMultimodalProvider, create_custom_provider
from app.core.config import Settings


class StoryGenerationAdapter:
    """Adapter to make EvaluationProvider compatible with StoryGenerationProvider interface."""
    
    def __init__(self, provider: EvaluationProvider):
        self._provider = provider
    
    @property
    def capability(self) -> StoryGenerationCapability:
        cap = self._provider.capability
        return StoryGenerationCapability(
            provider_name=cap.provider_name,
            model_id=cap.model_id,
            supported_generation_types=["outline", "beats", "characters", "dialogue", "full", "refine"],
            max_context_tokens=cap.max_context_tokens,
            supports_structured_output=cap.supports_structured_output,
            supports_streaming=cap.supports_streaming,
            cost_per_1m_input_usd=cap.cost_per_1m_input_usd,
            cost_per_1m_output_usd=cap.cost_per_1m_output_usd,
            rate_limit_rpm=cap.rate_limit_rpm,
            rate_limit_tpm=cap.rate_limit_tpm,
            supported_languages=cap.supported_languages,
        )
    
    async def generate(self, request: StoryGenerationRequest) -> StoryGenerationResponse:
        """Generate story content by adapting to evaluation interface."""
        # For story generation, we use a simplified approach
        # The actual generation is handled by the story_generator service
        # This adapter is mainly for capability registration
        raise NotImplementedError("Story generation uses dedicated service, not direct provider call")
    
    async def health_check(self) -> bool:
        return await self._provider.health_check()


class ProviderRegistry:
    """Registry for evaluation and story generation providers with capability-based routing."""

    def __init__(self, settings: Settings):
        self._eval_providers: Dict[str, EvaluationProvider] = {}
        self._story_providers: Dict[str, StoryGenerationProvider] = {}
        self._default_eval_provider_id = settings.DEFAULT_EVAL_PROVIDER
        self._default_story_provider_id = settings.DEFAULT_STORY_GENERATION_PROVIDER
        self._load_providers(settings)

    def _load_providers(self, settings: Settings):
        """Load configured providers from settings."""
        # Load Gemini (Google AI Studio) if API key provided
        if settings.GEMINI_API_KEY:
            try:
                gemini_provider = GeminiMultimodalProvider(settings.GEMINI_API_KEY)
                self._eval_providers["gemini-4-hydrogen"] = gemini_provider
                self._story_providers["gemini-4-hydrogen"] = StoryGenerationAdapter(gemini_provider)
            except Exception as e:
                print(f"Warning: Failed to load Gemini provider: {e}")

        # Load OpenAI (Direct) if API key provided
        if settings.OPENAI_API_KEY:
            try:
                openai_provider = OpenAIMultimodalProvider(settings.OPENAI_API_KEY)
                self._eval_providers["gpt-4o-mini"] = openai_provider
                self._story_providers["gpt-4o-mini"] = StoryGenerationAdapter(openai_provider)
            except Exception as e:
                print(f"Warning: Failed to load OpenAI provider: {e}")

        # Load Azure OpenAI if endpoint and deployment provided
        if settings.AZURE_OPENAI_ENDPOINT and settings.AZURE_OPENAI_DEPLOYMENT_NAME:
            try:
                azure_provider = AzureOpenAIMultimodalProvider(
                    endpoint=settings.AZURE_OPENAI_ENDPOINT,
                    deployment_name=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
                    api_key=settings.AZURE_OPENAI_API_KEY,
                    api_version=settings.AZURE_OPENAI_API_VERSION,
                )
                self._eval_providers["azure/gpt-4o-mini"] = azure_provider
                self._story_providers["azure/gpt-4o-mini"] = StoryGenerationAdapter(azure_provider)
            except Exception as e:
                print(f"Warning: Failed to load Azure OpenAI provider: {e}")

        # Load Vertex AI (Gemini) if project and location provided
        if settings.GOOGLE_CLOUD_PROJECT and settings.GOOGLE_CLOUD_LOCATION:
            try:
                vertex_provider = VertexAIMultimodalProvider(
                    project=settings.GOOGLE_CLOUD_PROJECT,
                    location=settings.GOOGLE_CLOUD_LOCATION,
                    credentials_path=settings.GOOGLE_APPLICATION_CREDENTIALS,
                )
                self._eval_providers["vertex_ai/gemini-4-hydrogen"] = vertex_provider
                self._story_providers["vertex_ai/gemini-4-hydrogen"] = StoryGenerationAdapter(vertex_provider)
            except Exception as e:
                print(f"Warning: Failed to load Vertex AI provider: {e}")

        # Load NVIDIA API Catalog if API key provided (PROC-001-AI-EVAL)
        if settings.NVIDIA_API_CATALOG_API_KEY:
            try:
                nvidia_provider = create_nvidia_provider(settings)
                if nvidia_provider:
                    self._eval_providers["nvidia/nemotron-nano-12b-v2-vl"] = nvidia_provider
                    self._story_providers["nvidia/nemotron-nano-12b-v2-vl"] = StoryGenerationAdapter(nvidia_provider)
            except Exception as e:
                print(f"Warning: Failed to load NVIDIA API Catalog provider: {e}")

        # Load Custom Provider if API key provided (PROC-001-CUSTOM)
        if settings.CUSTOM_API_KEY:
            try:
                custom_provider = create_custom_provider(settings)
                if custom_provider:
                    self._eval_providers["custom"] = custom_provider
                    self._story_providers["custom"] = StoryGenerationAdapter(custom_provider)
            except Exception as e:
                print(f"Warning: Failed to load Custom provider: {e}")

        # Validate default evaluation provider exists
        if self._default_eval_provider_id and self._default_eval_provider_id not in self._eval_providers:
            available = list(self._eval_providers.keys())
            if available:
                print(f"Warning: Default eval provider '{self._default_eval_provider_id}' not available. Using '{available[0]}'")
                self._default_eval_provider_id = available[0]
            else:
                print("Warning: No evaluation providers configured!")
                self._default_eval_provider_id = None
        
        # Validate default story generation provider exists
        if self._default_story_provider_id and self._default_story_provider_id not in self._story_providers:
            available = list(self._story_providers.keys())
            if available:
                print(f"Warning: Default story provider '{self._default_story_provider_id}' not available. Using '{available[0]}'")
                self._default_story_provider_id = available[0]
            else:
                print("Warning: No story generation providers configured!")
                self._default_story_provider_id = None

    def get_eval(self, provider_id: Optional[str] = None) -> EvaluationProvider:
        """Get evaluation provider by ID, falling back to default."""
        pid = provider_id or self._default_eval_provider_id
        if not pid:
            raise ValueError("No provider specified and no default configured")
        if pid not in self._eval_providers:
            available = list(self._eval_providers.keys())
            raise ValueError(f"Evaluation provider '{pid}' not configured. Available: {available}")
        return self._eval_providers[pid]

    def get_story(self, provider_id: Optional[str] = None) -> StoryGenerationProvider:
        """Get story generation provider by ID, falling back to default."""
        pid = provider_id or self._default_story_provider_id
        if not pid:
            raise ValueError("No story provider specified and no default configured")
        if pid not in self._story_providers:
            available = list(self._story_providers.keys())
            raise ValueError(f"Story generation provider '{pid}' not configured. Available: {available}")
        return self._story_providers[pid]

    def get(self, provider_id: Optional[str] = None) -> EvaluationProvider:
        """Backward compatibility - get evaluation provider."""
        return self.get_eval(provider_id)

    def list_eval_capabilities(self) -> List[ProviderCapability]:
        """List capabilities of all loaded evaluation providers."""
        return [p.capability for p in self._eval_providers.values()]

    def list_story_capabilities(self) -> List[StoryGenerationCapability]:
        """List capabilities of all loaded story generation providers."""
        return [p.capability for p in self._story_providers.values()]

    def list_capabilities(self) -> List[ProviderCapability]:
        """Backward compatibility - list evaluation capabilities."""
        return self.list_eval_capabilities()

    def get_eval_provider_ids(self) -> List[str]:
        """Get list of available evaluation provider IDs."""
        return list(self._eval_providers.keys())

    def get_story_provider_ids(self) -> List[str]:
        """Get list of available story generation provider IDs."""
        return list(self._story_providers.keys())

    def get_provider_ids(self) -> List[str]:
        """Backward compatibility - get evaluation provider IDs."""
        return self.get_eval_provider_ids()

    def validate_capabilities(self, provider_id: str, request: EvaluationRequest) -> None:
        """Validate that provider supports the request requirements."""
        provider = self.get_eval(provider_id)
        cap = provider.capability

        # Check language support
        transcript_lang = self._detect_language(request.transcript)
        if transcript_lang not in cap.supported_languages:
            raise CapabilityError(
                f"Language '{transcript_lang}' not supported by {provider_id}",
                provider_id,
                capability=f"language:{transcript_lang}",
                missing_capability=f"language:{transcript_lang}"
            )

        # Check modality support
        if "video" in [kf.mime_type for kf in request.keyframes if kf.mime_type.startswith("video")]:
            if "video" not in cap.supported_modalities:
                raise CapabilityError(
                    f"Native video not supported by {provider_id}",
                    provider_id,
                    capability="modality:video",
                    missing_capability="modality:video"
                )

        # Check context window (estimate tokens)
        est_tokens = self._estimate_tokens(request)
        if est_tokens > cap.max_context_tokens:
            raise CapabilityError(
                f"Request exceeds {provider_id} context window ({est_tokens} > {cap.max_context_tokens})",
                provider_id,
                capability=f"context_window:{cap.max_context_tokens}",
                missing_capability=f"context_window:{cap.max_context_tokens}"
            )

    async def health_check_all(self) -> Dict[str, bool]:
        """Check health of all providers."""
        results = {}
        for pid, provider in self._eval_providers.items():
            try:
                results[pid] = await provider.health_check()
            except Exception:
                results[pid] = False
        for pid, provider in self._story_providers.items():
            if pid not in results:  # Avoid duplicate checks
                try:
                    results[pid] = await provider.health_check()
                except Exception:
                    results[pid] = False
        return results

    def _detect_language(self, text: str) -> str:
        """Simple language detection - returns ISO 639-1 code."""
        # Check for Devanagari script (Hindi, Marathi, etc.)
        if any('\u0900' <= c <= '\u097F' for c in text):
            return "hi"
        # Check for Bengali script
        if any('\u0980' <= c <= '\u09FF' for c in text):
            return "bn"
        # Check for Telugu script
        if any('\u0C00' <= c <= '\u0C7F' for c in text):
            return "te"
        # Check for Tamil script
        if any('\u0B80' <= c <= '\u0BFF' for c in text):
            return "ta"
        # Check for Gujarati script
        if any('\u0A80' <= c <= '\u0AFF' for c in text):
            return "gu"
        # Check for Kannada script
        if any('\u0C80' <= c <= '\u0CFF' for c in text):
            return "kn"
        # Check for Malayalam script
        if any('\u0D00' <= c <= '\u0D7F' for c in text):
            return "ml"
        # Check for Gurmukhi script (Punjabi)
        if any('\u0A00' <= c <= '\u0A7F' for c in text):
            return "pa"
        # Check for Odia script
        if any('\u0B00' <= c <= '\u0B7F' for c in text):
            return "or"
        # Check for Arabic script
        if any('\u0600' <= c <= '\u06FF' for c in text) or \
           any('\u0750' <= c <= '\u077F' for c in text) or \
           any('\u08A0' <= c <= '\u08FF' for c in text) or \
           any('\uFB50' <= c <= '\uFDFF' for c in text) or \
           any('\uFE70' <= c <= '\uFEFF' for c in text):
            return "ar"
        # Default to English
        return "en"

    def _estimate_tokens(self, request: EvaluationRequest) -> int:
        """Rough token estimation for request."""
        # Rough estimate: 1 token ≈ 4 chars for English, more for other languages
        text_tokens = len(request.transcript) // 3
        # Keyframes: ~500 tokens each (base64 overhead + processing)
        image_tokens = len(request.keyframes) * 500
        # System prompt + schema overhead
        overhead = 2000
        return text_tokens + image_tokens + overhead


# Dependency injection helper
_provider_registry: Optional[ProviderRegistry] = None


def get_provider_registry() -> ProviderRegistry:
    """Get the global provider registry instance."""
    global _provider_registry
    if _provider_registry is None:
        from app.core.config import get_settings
        _provider_registry = ProviderRegistry(get_settings())
    return _provider_registry


def set_provider_registry(registry: ProviderRegistry):
    """Set the global provider registry (for testing)."""
    global _provider_registry
    _provider_registry = registry