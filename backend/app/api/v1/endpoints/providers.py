"""Provider evaluation API endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.providers.registry import get_provider_registry, ProviderRegistry
from app.providers.base import ProviderCapability, EvaluationRequest
from app.providers.usage_tracker import get_usage_tracker, UsageTracker
from app.core.exceptions import NotFoundError


router = APIRouter(prefix="/providers", tags=["providers"])


class ProviderCapabilityResponse(BaseModel):
    """Provider capability response model."""
    provider_name: str
    model_id: str
    supported_modalities: List[str]
    supported_languages: List[str]
    max_context_tokens: int
    supports_structured_output: bool
    supports_streaming: bool
    cost_per_1m_input_usd: float
    cost_per_1m_output_usd: float
    rate_limit_rpm: int
    rate_limit_tpm: int
    data_retention: str
    zero_retention_available: bool


class ProviderHealthResponse(BaseModel):
    """Provider health check response."""
    provider_id: str
    healthy: bool


class ProvidersListResponse(BaseModel):
    """List of available providers with capabilities."""
    providers: List[ProviderCapabilityResponse]
    default_provider: Optional[str] = None


class HealthCheckAllResponse(BaseModel):
    """Health check for all providers."""
    providers: List[ProviderHealthResponse]


@router.get("/evaluation", response_model=ProvidersListResponse)
async def list_evaluation_providers(
    registry: ProviderRegistry = Depends(get_provider_registry),
):
    """List all available evaluation providers with their capabilities."""
    capabilities = registry.list_capabilities()
    provider_ids = registry.get_provider_ids()

    return ProvidersListResponse(
        providers=[
            ProviderCapabilityResponse(
                provider_name=cap.provider_name,
                model_id=cap.model_id,
                supported_modalities=cap.supported_modalities,
                supported_languages=cap.supported_languages,
                max_context_tokens=cap.max_context_tokens,
                supports_structured_output=cap.supports_structured_output,
                supports_streaming=cap.supports_streaming,
                cost_per_1m_input_usd=cap.cost_per_1m_input_usd,
                cost_per_1m_output_usd=cap.cost_per_1m_output_usd,
                rate_limit_rpm=cap.rate_limit_rpm,
                rate_limit_tpm=cap.rate_limit_tpm,
                data_retention=cap.data_retention,
                zero_retention_available=cap.zero_retention_available,
            )
            for cap in capabilities
        ],
        default_provider=provider_ids[0] if provider_ids else None,
    )


@router.get("/evaluation/health", response_model=HealthCheckAllResponse)
async def check_all_providers_health(
    registry: ProviderRegistry = Depends(get_provider_registry),
):
    """Check health of all configured providers."""
    health_results = await registry.health_check_all()

    return HealthCheckAllResponse(
        providers=[
            ProviderHealthResponse(provider_id=pid, healthy=healthy)
            for pid, healthy in health_results.items()
        ]
    )


@router.get("/evaluation/{provider_id}/capabilities", response_model=ProviderCapabilityResponse)
async def get_provider_capabilities(
    provider_id: str,
    registry: ProviderRegistry = Depends(get_provider_registry),
):
    """Get capabilities for a specific provider."""
    try:
        provider = registry.get(provider_id)
    except ValueError as e:
        raise NotFoundError("Provider", provider_id) from e
    cap = provider.capability

    return ProviderCapabilityResponse(
        provider_name=cap.provider_name,
        model_id=cap.model_id,
        supported_modalities=cap.supported_modalities,
        supported_languages=cap.supported_languages,
        max_context_tokens=cap.max_context_tokens,
        supports_structured_output=cap.supports_structured_output,
        supports_streaming=cap.supports_streaming,
        cost_per_1m_input_usd=cap.cost_per_1m_input_usd,
        cost_per_1m_output_usd=cap.cost_per_1m_output_usd,
        rate_limit_rpm=cap.rate_limit_rpm,
        rate_limit_tpm=cap.rate_limit_tpm,
        data_retention=cap.data_retention,
        zero_retention_available=cap.zero_retention_available,
    )


@router.get("/evaluation/{provider_id}/health", response_model=ProviderHealthResponse)
async def check_provider_health(
    provider_id: str,
    registry: ProviderRegistry = Depends(get_provider_registry),
):
    """Check health of a specific provider."""
    try:
        provider = registry.get(provider_id)
    except ValueError:
        raise NotFoundError("Provider", provider_id)
    healthy = await provider.health_check()

    return ProviderHealthResponse(provider_id=provider_id, healthy=healthy)