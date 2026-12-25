"""Unit tests for PUB-003 PublishingService auto-publish & duplicate prevention (AC-PUB-003-003, -004, -005)."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from app.services.publishing_service import PublishingService, PublishingServiceError


class FakeRepo:
    """Fake repository sufficient for auto_publish_evaluate and is_duplicate_platform_post."""

    def __init__(self) -> None:
        self.posts: dict[str, MagicMock] = {}
        self.attempts: dict[str, MagicMock] = {}
        self.platform_posts: dict[str, MagicMock] = {}

    def list_publishing_policy_rules(self, policy_id: str):
        return []

    def list_scheduled_posts(self, workspace_id: str, *, social_account_id=None):
        return []

    def get_publishing_attempt_by_idempotency_key(self, idempotency_key: str):
        return self.attempts.get(idempotency_key)

    def get_platform_post_by_external_id(self, external_post_id: str):
        return self.platform_posts.get(external_post_id)

    def get_scheduled_post(self, post_id: str, *, workspace_id: str):
        return self.posts.get(post_id)

    def create_scheduled_post(self, **kwargs):
        post = MagicMock()
        post.id = kwargs["id"]
        post.workspace_id = kwargs["workspace_id"]
        post.state = kwargs.get("state", "draft")
        self.posts[kwargs["id"]] = post
        return post

    def update_scheduled_post(self, post_id: str, *, workspace_id: str = None, **kwargs):
        post = self.posts.get(post_id)
        if post is None:
            return None
        for key, value in kwargs.items():
            setattr(post, key, value)
        return post

    def create_publishing_attempt(self, **kwargs):
        attempt = MagicMock()
        attempt.id = kwargs["id"]
        attempt.idempotency_key = kwargs.get("idempotency_key")
        attempt.scheduled_post_id = kwargs.get("scheduled_post_id")
        self.attempts[kwargs.get("idempotency_key", kwargs["id"])] = attempt
        return attempt

    def create_platform_post(self, **kwargs):
        pp = MagicMock()
        pp.id = kwargs["id"]
        pp.scheduled_post_id = kwargs.get("scheduled_post_id")
        pp.external_post_id = kwargs.get("external_post_id")
        self.platform_posts[kwargs.get("external_post_id")] = pp
        return pp


class FakePublisher:
    def __init__(self, platform: str):
        self.platform = platform
        self.calls = []

    def publish_video(self, encrypted_token_ref, **kwargs):
        self.calls.append((encrypted_token_ref, kwargs))
        from app.services.platform_publisher import PlatformPublishResult

        return PlatformPublishResult(
            external_post_id=f"ext-{kwargs.get('caption','')[:5]}",
            permalink="https://example.com/post",
        )


class FakeRegistry:
    def __init__(self):
        self._publishers = {}

    def register(self, publisher):
        self._publishers[publisher.platform] = publisher

    def get(self, platform):
        return self._publishers.get(platform)


def _make_service():
    repo = FakeRepo()
    service = PublishingService(
        repository=repo,
        encryption_service=MagicMock(),
    )
    return service, repo


def test_is_duplicate_platform_post_by_external_id_true():
    """AC-PUB-003-005: Existing platform post with same external_post_id is duplicate."""
    service, repo = _make_service()
    from app.db.models import ScheduledPost, PlatformPost

    # Seed a scheduled post and platform post
    post = MagicMock()
    post.id = "post-1"
    post.workspace_id = "ws-1"
    repo.posts["post-1"] = post

    pp = MagicMock()
    pp.id = "pp-1"
    pp.scheduled_post_id = "post-1"
    pp.external_post_id = "ext-abc"
    repo.platform_posts["ext-abc"] = pp

    result = service.is_duplicate_platform_post(
        workspace_id="ws-1",
        social_account_id="acc-1",
        external_post_id="ext-abc",
    )
    assert result is True


def test_is_duplicate_platform_post_by_external_id_false():
    """AC-PUB-003-005: Non-existent external_post_id is not duplicate."""
    service, repo = _make_service()
    result = service.is_duplicate_platform_post(
        workspace_id="ws-1",
        social_account_id="acc-1",
        external_post_id="ext-nonexistent",
    )
    assert result is False


def test_is_duplicate_platform_post_by_idempotency_key_true():
    """AC-PUB-003-005: Existing attempt with same idempotency key is duplicate."""
    service, repo = _make_service()
    from app.db.models import ScheduledPost

    post = MagicMock()
    post.id = "post-1"
    post.workspace_id = "ws-1"
    repo.posts["post-1"] = post

    attempt = MagicMock()
    attempt.id = "attempt-1"
    attempt.idempotency_key = "autopublish:policy-1:clip-1"
    attempt.scheduled_post_id = "post-1"
    repo.attempts["autopublish:policy-1:clip-1"] = attempt

    result = service.is_duplicate_platform_post(
        workspace_id="ws-1",
        social_account_id="acc-1",
        request_hash="autopublish:policy-1:clip-1",
    )
    assert result is True