"""Provider package for ClipYantra AI integrations."""

from app.providers.base import (
    EvaluationProvider,
    ProviderCapability,
    EvaluationRequest,
    EvaluationResult,
    CapabilityError,
)

from app.providers.registry import ProviderRegistry, get_provider_registry, set_provider_registry
from app.providers.gemini_multimodal import GeminiMultimodalProvider
from app.providers.openai_multimodal import OpenAIMultimodalProvider
from app.providers.azure_openai_multimodal import AzureOpenAIMultimodalProvider
from app.providers.vertex_ai_multimodal import VertexAIMultimodalProvider
from app.providers.custom_multimodal import CustomMultimodalProvider, create_custom_provider
from app.providers.retry_policy import (
    with_provider_retry,
    ProviderRetryConfig,
    DEFAULT_RETRY_CONFIG,
    is_retryable_error,
    with_async_retry,
    create_retry_decorator,
)
from app.providers.usage_tracker import (
    UsageTracker,
    EvaluationUsage,
    get_usage_tracker,
    set_usage_tracker,
)

__all__ = [
    "EvaluationProvider",
    "ProviderCapability",
    "EvaluationRequest",
    "EvaluationResult",
    "CapabilityError",
    "ProviderRegistry",
    "get_provider_registry",
    "set_provider_registry",
    "GeminiMultimodalProvider",
    "OpenAIMultimodalProvider",
    "AzureOpenAIMultimodalProvider",
    "VertexAIMultimodalProvider",
    "CustomMultimodalProvider",
    "create_custom_provider",
    "with_provider_retry",
    "ProviderRetryConfig",
    "DEFAULT_RETRY_CONFIG",
    "is_retryable_error",
    "with_async_retry",
    "create_retry_decorator",
    "UsageTracker",
    "EvaluationUsage",
    "get_usage_tracker",
    "set_usage_tracker",
]