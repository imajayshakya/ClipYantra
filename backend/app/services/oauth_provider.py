"""PUB-001 OAuth provider service.

Implements OAuth 2.0 authorization code flow adapters for Instagram/Facebook
(Meta Graph API) and YouTube (YouTube Data API v3). Each provider generates
authorization URLs, exchanges authorization codes for tokens, and refreshes
expired access tokens.

No plaintext access tokens are ever logged or returned to the caller.
Token references are encrypted at rest via EncryptionService.
"""

from dataclasses import dataclass
from urllib.parse import urlencode

from app.services.encryption_service import EncryptionService, get_encryption_service


@dataclass(frozen=True)
class OAuthTokens:
    """OAuth token result from code exchange or refresh.

    access_token is the plaintext token received from the provider. It must
    be encrypted before persistence and never logged.
    """

    access_token: str
    refresh_token: str | None
    token_type: str
    expires_in: int | None
    scopes: list[str]


class OAuthProviderError(Exception):
    """Raised when an OAuth provider operation fails."""

    def __init__(self, message: str, provider: str, code: str = "OAUTH_PROVIDER_ERROR"):
        super().__init__(message)
        self.provider = provider
        self.code = code


class BaseOAuthProvider:
    """Base class for OAuth 2.0 authorization code flow providers."""

    def __init__(
        self,
        provider_name: str,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        authorization_url: str,
        token_url: str,
        scopes: list[str],
        encryption_service: EncryptionService | None = None,
    ) -> None:
        self.provider_name = provider_name
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.authorization_url = authorization_url
        self.token_url = token_url
        self.scopes = scopes
        self._encryption = encryption_service or get_encryption_service()

    def get_authorization_url(self, state: str) -> str:
        """Build the OAuth authorization URL with CSRF state parameter."""
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "scope": " ".join(self.scopes),
            "response_type": "code",
            "state": state,
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"{self.authorization_url}?{urlencode(params)}"

    def exchange_code(self, code: str) -> OAuthTokens:
        """Exchange an authorization code for access and refresh tokens.

        Must be implemented by subclasses.
        """
        raise NotImplementedError

    def refresh_access_token(self, refresh_token: str) -> OAuthTokens:
        """Refresh an expired access token using a refresh token.

        Must be implemented by subclasses.
        """
        raise NotImplementedError

    def encrypt_token(self, token: str) -> str:
        """Encrypt a plaintext token for at-rest storage."""
        return self._encryption.encrypt_token(token)

    def decrypt_token(self, encrypted_ref: str) -> str:
        """Decrypt an encrypted token reference back to plaintext."""
        return self._encryption.decrypt_token(encrypted_ref)


class InstagramOAuthProvider(BaseOAuthProvider):
    """OAuth 2.0 provider for Instagram/Facebook (Meta Graph API)."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        encryption_service: EncryptionService | None = None,
    ) -> None:
        super().__init__(
            provider_name="instagram",
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            authorization_url="https://www.facebook.com/v19.0/dialog/oauth",
            token_url="https://graph.facebook.com/v19.0/oauth/access_token",
            scopes=["instagram_basic", "instagram_content_publish", "pages_read_engagement",
                    "pages_manage_posts", "business_management"],
            encryption_service=encryption_service,
        )

    def exchange_code(self, code: str) -> OAuthTokens:
        """Exchange an authorization code for Meta access tokens."""
        import requests

        params = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "redirect_uri": self.redirect_uri,
            "code": code,
        }
        try:
            response = requests.get(self.token_url, params=params, timeout=30)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise OAuthProviderError(
                f"Failed to exchange authorization code for {self.provider_name}",
                self.provider_name,
                code="TOKEN_EXCHANGE_FAILED",
            ) from exc

        data = response.json()
        access_token = data.get("access_token")
        if not access_token:
            raise OAuthProviderError(
                f"No access token in response from {self.provider_name}",
                self.provider_name,
                code="MISSING_ACCESS_TOKEN",
            )

        # Exchange short-lived token for long-lived token
        long_lived = self._exchange_for_long_lived_token(access_token)
        if long_lived:
            access_token = long_lived.access_token

        return OAuthTokens(
            access_token=access_token,
            refresh_token=data.get("refresh_token"),
            token_type=data.get("token_type", "Bearer"),
            expires_in=data.get("expires_in"),
            scopes=self.scopes,
        )

    def _exchange_for_long_lived_token(self, short_lived_token: str) -> OAuthTokens | None:
        """Exchange a short-lived token for a long-lived token (Meta)."""
        import requests

        params = {
            "grant_type": "fb_exchange_token",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "fb_exchange_token": short_lived_token,
        }
        try:
            response = requests.get(self.token_url, params=params, timeout=30)
            response.raise_for_status()
        except requests.RequestException:
            return None

        data = response.json()
        access_token = data.get("access_token")
        if not access_token:
            return None

        return OAuthTokens(
            access_token=access_token,
            refresh_token=None,
            token_type="Bearer",
            expires_in=data.get("expires_in"),
            scopes=self.scopes,
        )

    def refresh_access_token(self, refresh_token: str) -> OAuthTokens:
        """Refresh a Meta access token."""
        import requests

        params = {
            "grant_type": "fb_exchange_token",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "fb_exchange_token": refresh_token,
        }
        try:
            response = requests.get(self.token_url, params=params, timeout=30)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise OAuthProviderError(
                f"Failed to refresh token for {self.provider_name}",
                self.provider_name,
                code="TOKEN_REFRESH_FAILED",
            ) from exc

        data = response.json()
        return OAuthTokens(
            access_token=data.get("access_token", ""),
            refresh_token=refresh_token,
            token_type=data.get("token_type", "Bearer"),
            expires_in=data.get("expires_in"),
            scopes=self.scopes,
        )


class YouTubeOAuthProvider(BaseOAuthProvider):
    """OAuth 2.0 provider for YouTube (YouTube Data API v3)."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        encryption_service: EncryptionService | None = None,
    ) -> None:
        super().__init__(
            provider_name="youtube",
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            authorization_url="https://accounts.google.com/o/oauth2/v2/auth",
            token_url="https://oauth2.googleapis.com/token",
            scopes=[
                "https://www.googleapis.com/auth/youtube.upload",
                "https://www.googleapis.com/auth/youtube.readonly",
            ],
            encryption_service=encryption_service,
        )

    def get_authorization_url(self, state: str) -> str:
        """Build the YouTube OAuth authorization URL."""
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "scope": " ".join(self.scopes),
            "response_type": "code",
            "state": state,
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"{self.authorization_url}?{urlencode(params)}"

    def exchange_code(self, code: str) -> OAuthTokens:
        """Exchange an authorization code for YouTube access tokens."""
        import requests

        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "code": code,
            "redirect_uri": self.redirect_uri,
            "grant_type": "authorization_code",
        }
        try:
            response = requests.post(self.token_url, data=data, timeout=30)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise OAuthProviderError(
                f"Failed to exchange authorization code for {self.provider_name}",
                self.provider_name,
                code="TOKEN_EXCHANGE_FAILED",
            ) from exc

        token_data = response.json()
        access_token = token_data.get("access_token")
        if not access_token:
            raise OAuthProviderError(
                f"No access token in response from {self.provider_name}",
                self.provider_name,
                code="MISSING_ACCESS_TOKEN",
            )

        return OAuthTokens(
            access_token=access_token,
            refresh_token=token_data.get("refresh_token"),
            token_type=token_data.get("token_type", "Bearer"),
            expires_in=token_data.get("expires_in"),
            scopes=self.scopes,
        )

    def refresh_access_token(self, refresh_token: str) -> OAuthTokens:
        """Refresh a YouTube access token."""
        import requests

        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
        try:
            response = requests.post(self.token_url, data=data, timeout=30)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise OAuthProviderError(
                f"Failed to refresh token for {self.provider_name}",
                self.provider_name,
                code="TOKEN_REFRESH_FAILED",
            ) from exc

        token_data = response.json()
        return OAuthTokens(
            access_token=token_data.get("access_token", ""),
            refresh_token=refresh_token,
            token_type=token_data.get("token_type", "Bearer"),
            expires_in=token_data.get("expires_in"),
            scopes=self.scopes,
        )


class OAuthProviderRegistry:
    """Registry of OAuth providers by platform name."""

    def __init__(self, encryption_service: EncryptionService | None = None) -> None:
        self._encryption = encryption_service or get_encryption_service()
        self._providers: dict[str, BaseOAuthProvider] = {}

    def register(self, provider: BaseOAuthProvider) -> None:
        self._providers[provider.provider_name] = provider

    def get(self, platform: str) -> BaseOAuthProvider:
        if platform not in self._providers:
            raise OAuthProviderError(
                f"No OAuth provider registered for platform: {platform}",
                platform,
                code="PROVIDER_NOT_FOUND",
            )
        return self._providers[platform]

    def platforms(self) -> list[str]:
        return sorted(self._providers.keys())


# Module-level registry singleton.
_provider_registry: OAuthProviderRegistry | None = None


def get_provider_registry() -> OAuthProviderRegistry:
    """Return the shared OAuth provider registry."""
    global _provider_registry
    if _provider_registry is None:
        _provider_registry = OAuthProviderRegistry()
    return _provider_registry
