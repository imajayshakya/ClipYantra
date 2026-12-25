"""Unit tests for PUB-002 PublishingRepository."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import SocialAccount, OAuthCredential
from app.repositories.publishing_repository import PublishingRepository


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


def _seed_account(sessions, workspace_id="ws-1", platform="instagram"):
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


def test_create_and_get_scheduled_post(sessions):
    account_id, workspace_id = _seed_account(sessions)
    repo = PublishingRepository(sessions)

    post = repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="draft",
    )
    assert post.id == "post-1"
    assert post.state == "draft"

    fetched = repo.get_scheduled_post(post.id, workspace_id=workspace_id)
    assert fetched is not None
    assert fetched.id == "post-1"
    assert fetched.workspace_id == workspace_id


def test_get_scheduled_post_workspace_isolation(sessions):
    account_id, workspace_id = _seed_account(sessions)
    repo = PublishingRepository(sessions)

    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="draft",
    )

    # Different workspace should not see it
    fetched = repo.get_scheduled_post("post-1", workspace_id="ws-2")
    assert fetched is None


def test_update_and_list_scheduled_posts(sessions):
    account_id, workspace_id = _seed_account(sessions)
    repo = PublishingRepository(sessions)

    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="draft",
    )
    repo.create_scheduled_post(
        id="post-2",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="shorts",
        metadata={},
        due_at=datetime(2027, 1, 1, 12, 0, tzinfo=UTC),
        state="scheduled",
    )

    updated = repo.update_scheduled_post("post-1", workspace_id=workspace_id, state="scheduled")
    assert updated.state == "scheduled"

    items = repo.list_scheduled_posts(workspace_id)
    assert len(items) == 2

    scheduled = repo.list_scheduled_posts(workspace_id, state="scheduled")
    assert len(scheduled) == 2

    drafts = repo.list_scheduled_posts(workspace_id, state="draft")
    assert len(drafts) == 0


def test_count_scheduled_posts(sessions):
    account_id, workspace_id = _seed_account(sessions)
    repo = PublishingRepository(sessions)

    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="draft",
    )
    repo.create_scheduled_post(
        id="post-2",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="shorts",
        metadata={},
        due_at=datetime(2027, 1, 1, 12, 0, tzinfo=UTC),
        state="scheduled",
    )

    assert repo.count_scheduled_posts(workspace_id) == 2
    assert repo.count_scheduled_posts(workspace_id, state="draft") == 1


def test_create_and_get_publishing_attempt(sessions):
    account_id, workspace_id = _seed_account(sessions)
    repo = PublishingRepository(sessions)

    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="draft",
    )

    attempt = repo.create_publishing_attempt(
        id="attempt-1",
        scheduled_post_id="post-1",
        idempotency_key="idem-key-1",
        request_hash="hash-1",
        response_ref=None,
        state="pending",
        retries=0,
        error={},
    )
    assert attempt.idempotency_key == "idem-key-1"

    found = repo.get_publishing_attempt_by_idempotency_key("idem-key-1")
    assert found is not None
    assert found.id == "attempt-1"

    missing = repo.get_publishing_attempt_by_idempotency_key("no-such-key")
    assert missing is None


def test_update_publishing_attempt(sessions):
    account_id, workspace_id = _seed_account(sessions)
    repo = PublishingRepository(sessions)

    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="draft",
    )
    attempt = repo.create_publishing_attempt(
        id="attempt-1",
        scheduled_post_id="post-1",
        idempotency_key="idem-key-1",
        state="pending",
        retries=0,
        error={},
    )

    updated = repo.update_publishing_attempt(
        attempt.id, state="completed", retries=1, response_ref="ext-123"
    )
    assert updated.state == "completed"
    assert updated.retries == 1
    assert updated.response_ref == "ext-123"

    attempts = repo.get_publishing_attempts_for_post("post-1")
    assert len(attempts) == 1


def test_create_and_get_platform_post(sessions):
    account_id, workspace_id = _seed_account(sessions)
    repo = PublishingRepository(sessions)

    repo.create_scheduled_post(
        id="post-1",
        workspace_id=workspace_id,
        social_account_id=account_id,
        category="reels",
        metadata={},
        due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
        state="draft",
    )

    platform_post = repo.create_platform_post(
        id="platform-1",
        scheduled_post_id="post-1",
        external_post_id="ext-123",
        permalink="https://example.com/post/ext-123",
        published_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    assert platform_post.external_post_id == "ext-123"

    found = repo.get_platform_post_by_scheduled_post("post-1")
    assert found is not None
    assert found.external_post_id == "ext-123"

    by_ext = repo.get_platform_post_by_external_id("ext-123")
    assert by_ext is not None
    assert by_ext.id == "platform-1"
