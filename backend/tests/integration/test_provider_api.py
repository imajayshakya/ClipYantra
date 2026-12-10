"""Integration tests for provider API endpoints."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from app.main import create_app
from app.core.config import Settings


class TestProviderEndpoints:
    """Integration tests for /api/v1/providers endpoints."""

    @pytest.fixture
    def mock_settings(self):
        """Create mock settings."""
        settings = MagicMock(spec=Settings)
        settings.GEMINI_API_KEY = "test-gemini-key"
        settings.OPENAI_API_KEY = "test-openai-key"
        settings.DEFAULT_EVAL_PROVIDER = "gemini-4-hydrogen"
        settings.API_V1_STR = "/api/v1"
        return settings

    @pytest.fixture
    def mock_registry(self, mock_settings):
        """Create a mocked provider registry."""
        from app.providers.base import ProviderCapability
        
        registry = MagicMock()
        registry.get_provider_ids.return_value = ["gemini-4-hydrogen", "gpt-4o-mini"]
        
        gemini_cap = ProviderCapability(
            provider_name="gemini",
            model_id="gemini-4-hydrogen",
            supported_modalities=["text", "image", "video"],
            supported_languages=["en", "hi", "bn", "te", "ta"],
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
        
        openai_cap = ProviderCapability(
            provider_name="openai",
            model_id="gpt-4o-mini",
            supported_modalities=["text", "image"],
            supported_languages=["en", "hi", "bn", "te", "ta"],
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
        
        registry.list_capabilities.return_value = [gemini_cap, openai_cap]
        
        # Create mock providers with proper async health_check methods
        gemini_provider = MagicMock()
        gemini_provider.capability = gemini_cap
        gemini_provider.health_check = AsyncMock(return_value=True)
        
        openai_provider = MagicMock()
        openai_provider.capability = openai_cap
        openai_provider.health_check = AsyncMock(return_value=True)
        
        def get_provider_side_effect(provider_id=None):
            if provider_id == "gemini-4-hydrogen":
                return gemini_provider
            elif provider_id == "gpt-4o-mini":
                return openai_provider
            elif provider_id is None:
                return gemini_provider
            else:
                raise ValueError(f"Provider '{provider_id}' not configured. Available: ['gemini-4-hydrogen', 'gpt-4o-mini']")
        
        registry.get.side_effect = get_provider_side_effect
        registry.health_check_all = AsyncMock(return_value={
            "gemini-4-hydrogen": True,
            "gpt-4o-mini": True,
        })
        return registry

    @pytest.fixture
    def client(self, mock_settings, mock_registry):
        """Create test client with mocked dependencies."""
        from app.providers.registry import get_provider_registry as get_registry_func
        
        # Create app with mocked config
        with patch('app.core.config.get_settings', return_value=mock_settings):
            app = create_app()
            # Override the FastAPI dependency
            app.dependency_overrides[get_registry_func] = lambda: mock_registry
            client = TestClient(app)
            yield client
            app.dependency_overrides.clear()

    def test_list_evaluation_providers(self, client):
        """Test GET /providers/evaluation returns all providers."""
        response = client.get("/api/v1/providers/evaluation")
        
        assert response.status_code == 200
        data = response.json()
        assert "providers" in data
        assert len(data["providers"]) == 2
        assert data["default_provider"] == "gemini-4-hydrogen"
        
        # Check first provider (Gemini)
        gemini = data["providers"][0]
        assert gemini["provider_name"] == "gemini"
        assert gemini["model_id"] == "gemini-4-hydrogen"
        assert "video" in gemini["supported_modalities"]
        assert gemini["supports_structured_output"] is True
        
        # Check second provider (OpenAI)
        openai = data["providers"][1]
        assert openai["provider_name"] == "openai"
        assert openai["model_id"] == "gpt-4o-mini"
        assert "video" not in openai["supported_modalities"]

    def test_check_all_providers_health(self, client):
        """Test GET /providers/evaluation/health returns health for all."""
        response = client.get("/api/v1/providers/evaluation/health")
        
        assert response.status_code == 200
        data = response.json()
        assert "providers" in data
        assert len(data["providers"]) == 2
        
        # Check health status
        statuses = {p["provider_id"]: p["healthy"] for p in data["providers"]}
        assert statuses["gemini-4-hydrogen"] is True
        assert statuses["gpt-4o-mini"] is True

    def test_get_specific_provider_capabilities(self, client):
        """Test GET /providers/evaluation/{provider_id}/capabilities."""
        response = client.get("/api/v1/providers/evaluation/gemini-4-hydrogen/capabilities")
        
        assert response.status_code == 200
        data = response.json()
        assert data["provider_name"] == "gemini"
        assert data["model_id"] == "gemini-4-hydrogen"
        assert "video" in data["supported_modalities"]

    def test_get_unknown_provider_capabilities_404(self, client):
        """Test GET capabilities for unknown provider returns 404."""
        response = client.get("/api/v1/providers/evaluation/unknown/capabilities")
        
        assert response.status_code == 404

    def test_check_specific_provider_health(self, client):
        """Test GET /providers/evaluation/{provider_id}/health."""
        response = client.get("/api/v1/providers/evaluation/gpt-4o-mini/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["provider_id"] == "gpt-4o-mini"
        assert data["healthy"] is True

    def test_check_unknown_provider_health_404(self, client):
        """Test health check for unknown provider returns 404."""
        response = client.get("/api/v1/providers/evaluation/unknown/health")
        
        assert response.status_code == 404


class TestProviderEndpointsNoProviders:
    """Integration tests when no providers configured."""

    @pytest.fixture
    def mock_settings(self):
        """Create mock settings with no API keys."""
        settings = MagicMock(spec=Settings)
        settings.GEMINI_API_KEY = None
        settings.OPENAI_API_KEY = None
        settings.DEFAULT_EVAL_PROVIDER = "gemini-4-hydrogen"
        settings.API_V1_STR = "/api/v1"
        return settings

    @pytest.fixture
    def mock_registry(self):
        """Create registry with no providers."""
        registry = MagicMock()
        registry.get_provider_ids.return_value = []
        registry.list_capabilities.return_value = []
        registry.health_check_all = AsyncMock(return_value={})
        return registry

    @pytest.fixture
    def client(self, mock_settings, mock_registry):
        """Create test client with overridden dependency."""
        from app.providers.registry import get_provider_registry as get_registry_func
        
        with patch('app.core.config.get_settings', return_value=mock_settings):
            app = create_app()
            # Override the FastAPI dependency properly
            app.dependency_overrides[get_registry_func] = lambda: mock_registry
            client = TestClient(app)
            yield client
            app.dependency_overrides.clear()

    def test_list_evaluation_providers_empty(self, client):
        """Test listing providers when none configured."""
        response = client.get("/api/v1/providers/evaluation")
        
        assert response.status_code == 200
        data = response.json()
        assert data["providers"] == []
        assert data["default_provider"] is None

    def test_check_all_providers_health_empty(self, client):
        """Test health check when no providers."""
        response = client.get("/api/v1/providers/evaluation/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["providers"] == []