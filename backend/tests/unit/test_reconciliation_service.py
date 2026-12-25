"""Unit tests for PUB-002 ReconciliationService."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import SocialAccount, OAuthCredential
from app.repositories.publishing_repository import PublishingRepository
from app.repositories.social_account_repository import SocialAccountRepository
from app.services.encryption_service import EncryptionService
from app.services.platform_publisher import PlatformPublisherError
from app.services.reconciliation_service import ReconciliationService


@pytest.fixture
def sessions():
    engine = create_engine(
        "sqlite:///:memory:",
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(
        bind=engine, class_=Session, expire_on_commit=False, autoflush=False, autocommit=False
    )
    return factory


def _seed_account_with_cred(sessions, workspace_id="ws-1", platform="instagram"):
    with sessions.begin() as db:
        account = SocialAccount(
            id="acc-1",
            workspace_id=workspace_id,
            platform=platform,
            platform_account_id="123456789",
            username="testuser",
            scopes={},
            status="connected",
        )
        db.add(account)
        cred = OAuthCredential(
            id="cred-1",
            social_account_id="acc-1",
            encrypted_token_ref="encrypted-ref-123",
            token_type="Bearer",
            expires_at=None,
            scopes={},
        )
        db.add(cred)
    return "acc-1", workspace_id


def test_reconcile_unknown_outcome_published(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = ReconciliationService(
        repository=repo,
        encryption_service=encryption,
    )

    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="unknown_outcome",
    )
    repo.create_platform_post(
        id="platform-1",
        scheduled_post_id="post-1",
        external_post_id="ext-123",
        permalink="https://example.com/post/ext-123",
        published_at=None,
    )

    # Mock the platform check to return published
    service._check_platform_post = lambda publisher, token_ref, ext_id: True

    result = service.reconcile_post("post-1", workspace_id=workspace_id)
    assert result["status"] == "reconciled_published"
    assert result["new_state"] == "published"

    # Verify state persisted
    post = repo.get_scheduled_post("post-1", workspace_id=workspace_id)
    assert post.state == "published"


def test_reconcile_unknown_outcome_failed(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = ReconciliationService(
        repository=repo,
        encryption_service=encryption,
    )

    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="unknown_outcome",
    )
    repo.create_platform_post(
        id="platform-1",
        scheduled_post_id="post-1",
        external_post_id="ext-123",
        permalink=None,
        published_at=None,
    )

    # Mock the platform check to return not published
    service._check_platform_post = lambda publisher, token_ref, ext_id: False

    result = service.reconcile_post("post-1", workspace_id=workspace_id)
    assert result["status"] == "reconciled_failed"
    assert result["new_state"] == "failed"

    post = repo.get_scheduled_post("post-1", workspace_id=workspace_id)
    assert post.state == "failed"


def test_reconcile_not_unknown_outcome_unchanged(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = ReconciliationService(
        repository=repo,
        encryption_service=encryption,
    )

    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="published",
    )

    result = service.reconcile_post("post-1", workspace_id=workspace_id)
    assert result["status"] == "not_unknown_outcome"
    assert result["new_state"] == "published"


def test_reconcile_not_found(sessions):
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = ReconciliationService(
        repository=repo,
        encryption_service=encryption,
    )

    result = service.reconcile_post("no-such-post", workspace_id="ws-1")
    assert result["status"] == "not_found"
    assert result["new_state"] is None


def test_reconcile_no_platform_post(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = ReconciliationService(
        repository=repo,
        encryption_service=encryption,
    )

    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="unknown_outcome",
    )
    # No platform post created

    result = service.reconcile_post("post-1", workspace_id=workspace_id)
    assert result["status"] == "no_platform_post"
    assert result["new_state"] == "unknown_outcome"


def test_reconcile_indeterminate_on_platform_error(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = ReconciliationService(
        repository=repo,
        encryption_service=encryption,
    )

    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="unknown_outcome",
    )
    repo.create_platform_post(
        id="platform-1",
        scheduled_post_id="post-1",
        external_post_id="ext-123",
        permalink=None,
        published_at=None,
    )

    # Mock the platform check to raise PlatformPublisherError
    service._check_platform_post = lambda publisher, token_ref, ext_id: (
        _ for _ in ()
    ).throw(PlatformPublisherError("api down", "instagram"))

    result = service.reconcile_post("post-1", workspace_id=workspace_id)
    assert result["status"] == "indeterminate"
    assert result["new_state"] == "unknown_outcome"


def test_reconcile_all_unknown(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = ReconciliationService(
        repository=repo,
        encryption_service=encryption,
    )

    # Create two unknown_outcome posts
    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="unknown_outcome",
    )
    repo.create_platform_post(
        id="platform-1",
        scheduled_post_id="post-1",
        external_post_id="ext-1",
        permalink=None,
        published_at=None,
    )
    repo.create_scheduled_post(
        id="post-2",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="shorts",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="unknown_outcome",
    )
    repo.create_platform_post(
        id="platform-2",
        scheduled_post_id="post-2",
        external_post_id="ext-2",
        permalink=None,
        published_at=None,
    )

    # Mock the platform check to return published for all
    service._check_platform_post = lambda publisher, token_ref, ext_id: True

    result = service.reconcile_all_unknown(workspace_id=workspace_id)
    assert result["reconciled_count"] == 2
    assert len(result["results"]) == 2
    assert all(r["new_state"] == "published" for r in result["results"])
