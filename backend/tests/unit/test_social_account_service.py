"""Unit tests for PUB-001 SocialAccountService."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from uuid import uuid4

from app.db.base import Base
from app.db.models import SocialAccount
from app.repositories.social_account_repository import SocialAccountRepository
from app.services.encryption_service import EncryptionService
from app.services.oauth_provider import OAuthTokens, OAuthProviderRegistry
from app.services.social_account_service import SocialAccountService


class FakeProvider:
    def __init__(self, tokens: OAuthTokens) -> None:
        self.tokens = tokens
        self.exchanged_code = None

    def get_authorization_url(self, state: str) -> str:
        return f"https://example.com/auth?state={state}"

    def exchange_code(self, code: str) -> OAuthTokens:
        self.exchanged_code = code
        return self.tokens

    def refresh_access_token(self, refresh_token: str) -> OAuthTokens:
        return self.tokens


class FakeRegistry:
    def __init__(self, provider) -> None:
        self._provider = provider

    def get(self, platform: str):
        return self._provider

    def platforms(self):
        return ["instagram", "youtube"]


@pytest.fixture
def encryption():
    return EncryptionService(key_material=b"k" * 32)


@pytest.fixture
def provider():
    return FakeProvider(
        OAuthTokens(
            access_token="access-token",
            refresh_token="refresh-token",
            token_type="Bearer",
            expires_in=3600,
            scopes=["scope1"],
        )
    )


@pytest.fixture
def registry(provider):
    return FakeRegistry(provider)


@pytest.fixture
def service():
    engine = create_engine(
        "sqlite:///:memory:",
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    sync_factory = sessionmaker(
        bind=engine, class_=Session, expire_on_commit=False, autoflush=False, autocommit=False
    )
    repo = SocialAccountRepository(sync_factory)
    return SocialAccountService(
        repository=repo,
        encryption_service=EncryptionService(key_material=b"k" * 32),
        provider_registry=FakeRegistry(
            FakeProvider(
                OAuthTokens(
                    access_token="access-token",
                    refresh_token="refresh-token",
                    token_type="Bearer",
                    expires_in=3600,
                    scopes=["scope1"],
                )
            )
        ),
    )


def test_initiate_oauth_connect_returns_url(service):
    url = service.initiate_oauth_connect(
        workspace_id="ws-1",
        platform="instagram",
        redirect_uri="https://example.com/callback",
        state="state-123",
    )
    assert "state-123" in url


def test_complete_oauth_connect_creates_account(service):
    account = service.complete_oauth_connect(
        workspace_id="ws-1",
        platform="instagram",
        code="auth-code",
        state="state-123",
        redirect_uri="https://example.com/callback",
    )
    assert account.platform == "instagram"
    assert account.status == "connected"
    assert account.workspace_id == "ws-1"


def test_list_social_accounts(service):
    service.complete_oauth_connect(
        workspace_id="ws-1",
        platform="instagram",
        code="code-1",
        state="state-1",
        redirect_uri="https://example.com/callback",
    )
    items, total = service.list_social_accounts("ws-1")
    assert total == 1
    assert len(items) == 1


def test_disconnect_social_account(service):
    account = service.complete_oauth_connect(
        workspace_id="ws-1",
        platform="youtube",
        code="code-2",
        state="state-2",
        redirect_uri="https://example.com/callback",
    )
    result = service.disconnect_social_account(
        workspace_id="ws-1", account_id=account.id
    )
    assert result is True

    updated = service.repository.get_social_account_by_id(
        account.id, workspace_id="ws-1"
    )
    assert updated.status == "disconnected"


def test_disconnect_unknown_account_returns_false(service):
    result = service.disconnect_social_account(
        workspace_id="ws-1", account_id=uuid4()
    )
    assert result is False


def test_create_and_list_publishing_policy(service):
    account = service.complete_oauth_connect(
        workspace_id="ws-1",
        platform="instagram",
        code="code-3",
        state="state-3",
        redirect_uri="https://example.com/callback",
    )
    policy = service.create_or_update_publishing_policy(
        workspace_id="ws-1",
        account_id=account.id,
        category="reels",
        mode="automatic",
        auto_publish_enabled=True,
    )
    assert policy.mode == "automatic"
    assert policy.auto_publish_enabled is True
    assert policy.category == "reels"

    items, total = service.list_publishing_policies("ws-1")
    assert total == 1
    assert items[0].id == policy.id
