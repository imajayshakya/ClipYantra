"""Unit tests for PUB-002 PublishingService."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import SocialAccount, OAuthCredential
from app.repositories.publishing_repository import PublishingRepository
from app.repositories.social_account_repository import SocialAccountRepository
from app.services.encryption_service import EncryptionService
from app.services.platform_publisher import (
    PlatformPublisherError,
    PlatformPublishResult,
    get_publisher_registry,
)
from app.services.publishing_service import PublishingService, PublishingServiceError


class FakePublisher:
    """Fake platform publisher for service tests."""

    def __init__(self, platform: str, result=None, error: Exception | None = None):
        self.platform = platform
        self.result = result or PlatformPublishResult(
            external_post_id="ext-123", permalink="https://example.com/ext-123"
        )
        self.error = error
        self.calls = []

    def publish_video(self, encrypted_token_ref, **kwargs):
        self.calls.append((encrypted_token_ref, kwargs))
        if self.error:
            raise self.error
        return self.result


class FakeRegistry:
    def __init__(self):
        self._publishers = {}

    def register(self, publisher):
        self._publishers[publisher.platform] = publisher

    def get(self, platform):
        return self._publishers[platform]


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


def test_schedule_post_creates_draft(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = PublishingService(
        repository=repo,
        encryption_service=encryption,
    )

    post = service.schedule_post(
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    assert post.state == "draft"
    assert post.category == "reels"
    assert post.workspace_id == workspace_id


def test_approve_post_transitions(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = PublishingService(
        repository=repo,
        encryption_service=encryption,
    )

    post = service.schedule_post(
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    # Move to awaiting_approval manually via repository
    repo.update_scheduled_post(post.id, workspace_id=workspace_id, state="awaiting_approval")

    approved = service.approve_post(post.id, workspace_id=workspace_id)
    assert approved.state == "scheduled"


def test_approve_invalid_state_raises(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = PublishingService(
        repository=repo,
        encryption_service=encryption,
    )

    post = service.schedule_post(
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    # state is "draft", not awaiting_approval
    with pytest.raises(PublishingServiceError) as exc:
        service.approve_post(post.id, workspace_id=workspace_id)
    assert exc.value.code == "INVALID_STATE_TRANSITION"


def test_cancel_post_transitions(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = PublishingService(
        repository=repo,
        encryption_service=encryption,
    )

    post = service.schedule_post(
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    repo.update_scheduled_post(post.id, workspace_id=workspace_id, state="scheduled")

    cancelled = service.cancel_post(post.id, workspace_id=workspace_id)
    assert cancelled.state == "cancelled"


def test_retry_unknown_outcome_requires_reconciliation(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = PublishingService(
        repository=repo,
        encryption_service=encryption,
    )

    post = service.schedule_post(
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    repo.update_scheduled_post(post.id, workspace_id=workspace_id, state="unknown_outcome")

    with pytest.raises(PublishingServiceError) as exc:
        service.retry_post(post.id, workspace_id=workspace_id)
    assert exc.value.code == "REQUIRES_RECONCILIATION"


def test_retry_failed_transitions_to_retry_wait(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = PublishingService(
        repository=repo,
        encryption_service=encryption,
    )

    post = service.schedule_post(
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    repo.update_scheduled_post(post.id, workspace_id=workspace_id, state="failed")

    retried = service.retry_post(post.id, workspace_id=workspace_id)
    assert retried.state == "retry_wait"


def test_record_attempt_idempotency(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = PublishingService(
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
        state="draft",
    )

    attempt1 = service.record_attempt(
        scheduled_post_id="post-1",
        idempotency_key="idem-1",
        state="pending",
    )
    attempt2 = service.record_attempt(
        scheduled_post_id="post-1",
        idempotency_key="idem-1",
        state="pending",
    )
    assert attempt1.id == attempt2.id


def test_publish_post_success_flow(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = PublishingService(
        repository=repo,
        encryption_service=encryption,
    )

    # Register fake instagram publisher on registry singleton
    from app.services.platform_publisher import get_publisher_registry

    registry = get_publisher_registry()
    registry._publishers["instagram"] = FakePublisher("instagram")

    post = service.schedule_post(
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    repo.update_scheduled_post(post.id, workspace_id=workspace_id, state="awaiting_approval")
    repo.update_scheduled_post(post.id, workspace_id=workspace_id, state="scheduled")

    published = service.publish_post(
        post_id=post.id,
        workspace_id=workspace_id,
        video_url="https://example.com/video.mp4",
        idempotency_key="idem-publish-1",
        caption="Test caption",
    )
    assert published.state == "published"


def test_publish_post_missing_credential_raises(sessions):
    account_id, workspace_id = _seed_account_with_cred(sessions)
    # Remove credential
    repo = PublishingRepository(sessions)
    encryption = EncryptionService(key_material=b"k" * 32)
    service = PublishingService(
        repository=repo,
        encryption_service=encryption,
    )

    # Create account without credential by bypassing seed
    from app.db.models import SocialAccount

    with sessions.begin() as db:
        account = SocialAccount(
            id="acc-no-cred",
            workspace_id=workspace_id,
            platform="instagram",
            platform_account_id="999",
            username="nouser",
            scopes={},
            status="connected",
        )
        db.add(account)

    post = service.schedule_post(
        workspace_id=workspace_id,
        social_account_id="acc-no-cred",
        category="reels",
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    repo.update_scheduled_post(post.id, workspace_id=workspace_id, state="scheduled")

    with pytest.raises(PublishingServiceError) as exc:
        service.publish_post(
            post_id=post.id,
            workspace_id=workspace_id,
            video_url="https://example.com/video.mp4",
            idempotency_key="idem-publish-2",
        )
    assert exc.value.code == "MISSING_CREDENTIAL"
