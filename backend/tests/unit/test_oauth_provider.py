"""Unit tests for PUB-001 OAuth provider adapters."""

from app.services.oauth_provider import (
    InstagramOAuthProvider,
    OAuthProviderError,
    OAuthProviderRegistry,
    OAuthTokens,
    YouTubeOAuthProvider,
)


def test_instagram_authorization_url_contains_state():
    provider = InstagramOAuthProvider(
        client_id="test-client-id",
        client_secret="test-secret",
        redirect_uri="https://example.com/callback",
    )
    state = "test-state-123"
    url = provider.get_authorization_url(state)
    assert "facebook.com/v19.0/dialog/oauth" in url
    assert f"state={state}" in url
    assert "access_type=offline" in url
    assert "prompt=consent" in url


def test_youtube_authorization_url_contains_state():
    provider = YouTubeOAuthProvider(
        client_id="test-client-id",
        client_secret="test-secret",
        redirect_uri="https://example.com/callback",
    )
    state = "test-state-456"
    url = provider.get_authorization_url(state)
    assert "accounts.google.com/o/oauth2/v2/auth" in url
    assert f"state={state}" in url
    assert "access_type=offline" in url


def test_registry_register_and_get():
    registry = OAuthProviderRegistry()
    provider = InstagramOAuthProvider(
        client_id="cid", client_secret="secret", redirect_uri="https://example.com/callback"
    )
    registry.register(provider)
    assert registry.get("instagram") is provider
    assert registry.platforms() == ["instagram"]


def test_registry_get_unknown_raises():
    registry = OAuthProviderRegistry()
    try:
        registry.get("unknown-platform")
    except OAuthProviderError as exc:
        assert exc.code == "PROVIDER_NOT_FOUND"
    else:
        raise AssertionError("Expected OAuthProviderError")


def test_oauth_tokens_dataclass():
    tokens = OAuthTokens(
        access_token="access-123",
        refresh_token="refresh-456",
        token_type="Bearer",
        expires_in=3600,
        scopes=["scope1", "scope2"],
    )
    assert tokens.access_token == "access-123"
    assert tokens.refresh_token == "refresh-456"
    assert tokens.token_type == "Bearer"
    assert tokens.expires_in == 3600
    assert tokens.scopes == ["scope1", "scope2"]
