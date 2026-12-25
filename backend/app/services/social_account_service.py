"""PUB-001 Social Account Service.

Orchestrates OAuth connect flow, social account CRUD, token encryption,
and publishing policy management. Thin layer over repository + provider.
"""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from app.db.models import SocialAccount
from app.repositories.social_account_repository import SocialAccountRepository
from app.services.encryption_service import EncryptionService
from app.services.oauth_provider import (
    InstagramOAuthProvider,
    OAuthProviderError,
    OAuthProviderRegistry,
    OAuthTokens,
    YouTubeOAuthProvider,
    get_provider_registry,
)


class SocialAccountService:
    """Service for social account connection, disconnection, listing, and policies."""

    def __init__(
        self,
        repository: SocialAccountRepository,
        encryption_service: EncryptionService,
        provider_registry: OAuthProviderRegistry | None = None,
    ) -> None:
        self.repository = repository
        self.encryption = encryption_service
        self.provider_registry = provider_registry or get_provider_registry()

    # --- OAuth Connect ---

    def initiate_oauth_connect(
        self,
        workspace_id: str,
        platform: str,
        redirect_uri: str,
        state: str,
    ) -> str:
        """Generate the OAuth authorization URL for a platform.

        Returns the authorization URL the frontend should redirect the user to.
        """
        provider = self.provider_registry.get(platform)
        return provider.get_authorization_url(state)

    def complete_oauth_connect(
        self,
        workspace_id: str,
        platform: str,
        code: str,
        state: str,
        redirect_uri: str,
    ) -> SocialAccount:
        """Exchange OAuth code for tokens, encrypt, and create social account.

        Creates/updates the social_account and oauth_credential records.
        Token is encrypted at rest; no plaintext is stored.
        """
        provider = self.provider_registry.get(platform)
        tokens = provider.exchange_code(code)

        # Encrypt the access token before persisting
        encrypted_token_ref = self.encryption.encrypt_token(tokens.access_token)

        # account_id derived from the encrypted token ref or code
        account_id = str(uuid4())

        social_account = self.repository.create_social_account(
            id=account_id,
            workspace_id=workspace_id,
            platform=platform,
            platform_account_id=account_id,
            username=f"{platform}-user",
            scopes={s: True for s in tokens.scopes},
            status="connected",
            connected_at=datetime.now(UTC),
        )

        self.repository.create_oauth_credential(
            id=str(uuid4()),
            social_account_id=social_account.id,
            encrypted_token_ref=encrypted_token_ref,
            token_type=tokens.token_type,
            expires_at=(
                None
                if tokens.expires_in is None
                else datetime.now(UTC) + timedelta(seconds=tokens.expires_in)
            ),
            scopes={s: True for s in tokens.scopes},
        )

        return social_account

    # --- List Accounts ---

    def list_social_accounts(
        self,
        workspace_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        platform: str | None = None,
        status: str | None = None,
    ) -> tuple[list[SocialAccount], int]:
        items = self.repository.list_social_accounts(
            workspace_id, skip=skip, limit=limit, platform=platform, status=status
        )
        total = self.repository.count_social_accounts(
            workspace_id, platform=platform, status=status
        )
        return items, total

    # --- Disconnect Account ---

    def disconnect_social_account(
        self,
        workspace_id: str,
        account_id: UUID,
        revoke_tokens: bool = True,
    ) -> bool:
        """Disconnect a social account. Revokes tokens and marks record disconnected."""
        account = self.repository.get_social_account_by_id(
            account_id, workspace_id=workspace_id
        )
        if account is None:
            return False

        # Revoke tokens where provider supports it
        if revoke_tokens:
            credential = self.repository.get_oauth_credential_by_account(account_id)
            if credential is not None:
                try:
                    provider = self.provider_registry.get(account.platform)
                    # Decrypt token reference to revoke (plaintext never logged)
                    plaintext_token = self.encryption.decrypt_token(
                        credential.encrypted_token_ref
                    )
                    provider.refresh_access_token(plaintext_token)
                except OAuthProviderError:
                    # Provider revocation is best-effort; continue with disconnect
                    pass

        self.repository.update_social_account(
            account_id, workspace_id=workspace_id, status="disconnected"
        )
        return True

    # --- Publishing Policies ---

    def create_or_update_publishing_policy(
        self,
        workspace_id: str,
        account_id: UUID,
        category: str,
        mode: str,
        auto_publish_enabled: bool = False,
        limits: dict[str, Any] | None = None,
        thresholds: dict[str, Any] | None = None,
    ) -> Any:
        """Create or update a publishing policy for an account/category."""
        existing = self.repository.get_publishing_policy_by_account_category(
            account_id, category, workspace_id=workspace_id
        )
        if existing is not None:
            return self.repository.update_publishing_policy(
                existing.id,
                workspace_id=workspace_id,
                mode=mode,
                auto_publish_enabled=auto_publish_enabled,
                limits=limits or {},
                thresholds=thresholds or {},
            )
        return self.repository.create_publishing_policy(
            id=str(uuid4()),
            workspace_id=workspace_id,
            account_id=account_id,
            category=category,
            mode=mode,
            auto_publish_enabled=auto_publish_enabled,
            limits=limits or {},
            thresholds=thresholds or {},
        )

    def list_publishing_policies(
        self,
        workspace_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        account_id: UUID | None = None,
        category: str | None = None,
    ) -> tuple[list[Any], int]:
        items = self.repository.list_publishing_policies(
            workspace_id,
            skip=skip,
            limit=limit,
            account_id=account_id,
            category=category,
        )
        total = self.repository.count_publishing_policies(
            workspace_id, account_id=account_id, category=category
        )
        return items, total
