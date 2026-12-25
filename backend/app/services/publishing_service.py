"""PUB-002 Publishing Service.

Orchestrates scheduled post lifecycle: schedule, approve, cancel, retry,
attempt tracking with idempotency, and state machine transitions.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from app.db.models import (
    PublishingSchedule,
    PublishingPolicy,
    PublishingPolicyRule,
    ScheduledPost,
)
from app.repositories.publishing_repository import PublishingRepository
from app.services.encryption_service import EncryptionService
from app.services.policy_evaluator import PolicyEvaluator
from app.services.platform_publisher import (
    PlatformPublishResult,
    PlatformPublisherError,
    get_publisher_registry,
)
from app.services.reconciliation_service import ReconciliationService


class PublishingServiceError(Exception):
    """Raised when a publishing service operation fails."""

    def __init__(self, message: str, code: str = "PUBLISHING_SERVICE_ERROR"):
        super().__init__(message)
        self.code = code


# Valid state transitions for the scheduled post state machine.
_STATE_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"awaiting_approval", "cancelled"},
    "awaiting_approval": {"scheduled", "cancelled", "rejected"},
    "scheduled": {"claimed", "cancelled"},
    "claimed": {"uploading", "cancelled", "failed"},
    "uploading": {"processing_on_platform", "failed", "unknown_outcome"},
    "processing_on_platform": {"published", "failed", "unknown_outcome"},
    "published": {"retry_wait", "cancelled"},
    "retry_wait": {"scheduled", "failed"},
    "unknown_outcome": {"scheduled", "failed"},  # only after reconciliation
    "failed": {"retry_wait", "cancelled"},
    "cancelled": set(),
    "needs_reconnect": {"scheduled"},
    "rejected": {"draft"},
}


class PublishingService:
    """Service for scheduled post lifecycle and publishing execution."""

    def __init__(
        self,
        repository: PublishingRepository,
        encryption_service: EncryptionService,
        reconciliation_service: ReconciliationService | None = None,
    ) -> None:
        self.repository = repository
        self.encryption = encryption_service
        self.reconciliation = reconciliation_service or ReconciliationService(
            repository, encryption_service
        )
        self.publisher_registry = get_publisher_registry()

    # --- Schedule ---

    def schedule_post(
        self,
        workspace_id: str,
        social_account_id: str,
        category: str,
        due_at: datetime,
        clip_version_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> ScheduledPost:
        """Create a scheduled post in draft state."""
        post = self.repository.create_scheduled_post(
            id=str(uuid4()),
            workspace_id=workspace_id,
            clip_version_id=clip_version_id,
            social_account_id=social_account_id,
            category=category,
            metadata=metadata or {},
            due_at=due_at,
            state="draft",
        )
        return post

    # --- Approve ---

    def approve_post(
        self, post_id: UUID, *, workspace_id: str
    ) -> ScheduledPost | None:
        """Approve a scheduled post: awaiting_approval -> scheduled."""
        post = self.repository.get_scheduled_post(post_id, workspace_id=workspace_id)
        if post is None:
            return None
        if post.state != "awaiting_approval":
            raise PublishingServiceError(
                f"Cannot approve post in state '{post.state}'",
                code="INVALID_STATE_TRANSITION",
            )
        return self.repository.update_scheduled_post(
            post_id, workspace_id=workspace_id, state="scheduled"
        )

    # --- Cancel ---

    def cancel_post(
        self, post_id: UUID, *, workspace_id: str
    ) -> ScheduledPost | None:
        """Cancel a scheduled post (from draft, awaiting_approval, scheduled, claimed)."""
        post = self.repository.get_scheduled_post(post_id, workspace_id=workspace_id)
        if post is None:
            return None
        if post.state in {"cancelled", "published"}:
            raise PublishingServiceError(
                f"Cannot cancel post in state '{post.state}'",
                code="INVALID_STATE_TRANSITION",
            )
        return self.repository.update_scheduled_post(
            post_id, workspace_id=workspace_id, state="cancelled"
        )

    # --- Retry ---

    def retry_post(
        self, post_id: UUID, *, workspace_id: str
    ) -> ScheduledPost | None:
        """Retry a failed or unknown outcome post.

        Unknown outcome posts require reconciliation before retry.
        """
        post = self.repository.get_scheduled_post(post_id, workspace_id=workspace_id)
        if post is None:
            return None
        if post.state == "unknown_outcome":
            raise PublishingServiceError(
                "Post is in unknown_outcome state; reconcile before retry",
                code="REQUIRES_RECONCILIATION",
            )
        if post.state not in {"failed", "retry_wait"}:
            raise PublishingServiceError(
                f"Cannot retry post in state '{post.state}'",
                code="INVALID_STATE_TRANSITION",
            )
        return self.repository.update_scheduled_post(
            post_id, workspace_id=workspace_id, state="retry_wait"
        )

    # --- State machine helper ---

    def _validate_transition(self, current: str, next_state: str) -> None:
        allowed = _STATE_TRANSITIONS.get(current, set())
        if next_state not in allowed:
            raise PublishingServiceError(
                f"Invalid state transition from '{current}' to '{next_state}'",
                code="INVALID_STATE_TRANSITION",
            )

    # --- Attempt tracking ---

    def record_attempt(
        self,
        scheduled_post_id: UUID,
        idempotency_key: str,
        *,
        request_hash: str | None = None,
        response_ref: str | None = None,
        state: str = "pending",
        retries: int = 0,
        error: dict[str, Any] | None = None,
    ) -> Any:
        """Record a publishing attempt with idempotency key."""
        existing = self.repository.get_publishing_attempt_by_idempotency_key(
            idempotency_key
        )
        if existing is not None:
            return existing
        return self.repository.create_publishing_attempt(
            id=str(uuid4()),
            scheduled_post_id=str(scheduled_post_id),
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            response_ref=response_ref,
            state=state,
            retries=retries,
            error=error or {},
        )

    # --- Publish execution ---

    def publish_post(
        self,
        post_id: UUID,
        *,
        workspace_id: str,
        video_url: str,
        idempotency_key: str,
        caption: str = "",
        title: str = "",
        description: str = "",
    ) -> ScheduledPost | None:
        """Execute publishing for a scheduled post via the platform adapter.

        Transitions: scheduled -> claimed -> uploading -> processing_on_platform -> published.
        On failure: -> failed or unknown_outcome.
        """
        post = self.repository.get_scheduled_post(post_id, workspace_id=workspace_id)
        if post is None:
            return None
        if post.state != "scheduled":
            raise PublishingServiceError(
                f"Cannot publish post in state '{post.state}'",
                code="INVALID_STATE_TRANSITION",
            )

        # Idempotency: skip if an attempt already exists for this key
        existing = self.repository.get_publishing_attempt_by_idempotency_key(
            idempotency_key
        )
        if existing is not None:
            return post

        # Claim -> uploading
        post = self.repository.update_scheduled_post(
            post_id, workspace_id=workspace_id, state="claimed"
        )
        post = self.repository.update_scheduled_post(
            post_id, workspace_id=workspace_id, state="uploading"
        )

        # Record attempt
        attempt = self.record_attempt(
            scheduled_post_id=post_id,
            idempotency_key=idempotency_key,
            state="in_progress",
        )

        # Resolve the social account and its OAuth credential within a session
        # so the related credential is not accessed on a detached instance.
        from app.repositories.social_account_repository import SocialAccountRepository

        account_repo = SocialAccountRepository(self.repository.sessions)
        account = account_repo.get_social_account_by_id(
            post.social_account_id, workspace_id=workspace_id
        )
        if account is None:
            raise PublishingServiceError(
                "No social account found for scheduled post",
                code="MISSING_ACCOUNT",
            )
        credential = account_repo.get_oauth_credential_by_account(post.social_account_id)
        if credential is None:
            raise PublishingServiceError(
                "No OAuth credential found for social account",
                code="MISSING_CREDENTIAL",
            )
        encrypted_token_ref = credential.encrypted_token_ref

        publisher = self.publisher_registry.get(account.platform)

        try:
            result: PlatformPublishResult = publisher.publish_video(
                encrypted_token_ref=encrypted_token_ref,
                account_id=str(post.social_account_id),
                video_url=video_url,
                caption=caption,
                title=title,
                description=description,
            )
        except PlatformPublisherError as exc:
            # Mark attempt failed
            self.repository.update_publishing_attempt(
                attempt.id,
                state="failed",
                retries=attempt.retries + 1,
                error={"code": exc.code, "message": str(exc)},
            )
            post = self.repository.update_scheduled_post(
                post_id, workspace_id=workspace_id, state="failed"
            )
            return post

        # Success -> published
        post = self.repository.update_scheduled_post(
            post_id, workspace_id=workspace_id, state="published"
        )
        self.repository.update_publishing_attempt(
            attempt.id,
            state="completed",
            response_ref=result.external_post_id,
        )
        self.repository.create_platform_post(
            id=str(uuid4()),
            scheduled_post_id=str(post_id),
            external_post_id=result.external_post_id,
            permalink=result.permalink,
            published_at=datetime.now(UTC),
        )
        return post

    # --- PUB-003: Auto-publish evaluation ---

    def auto_publish_evaluate(
        self,
        workspace_id: str,
        *,
        policy_id: str | None = None,
        clip_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Evaluate automatic/hybrid policies for auto-publish eligibility.

        For each policy, evaluates rules and checks limits/thresholds.
        Returns a summary with per-policy results.
        """
        # Gather policies to evaluate
        from app.repositories.social_account_repository import SocialAccountRepository

        account_repo = SocialAccountRepository(self.repository.sessions)
        policy_repo = self.repository  # PublishingRepository has access to policies via session

        # Build a list of policies. Since PublishingRepository doesn't expose
        # policy CRUD yet, query directly through the session.
        with self.repository.sessions.begin() as db:
            from sqlalchemy import select

            query = select(PublishingPolicy).where(PublishingPolicy.workspace_id == workspace_id)
            if policy_id:
                query = query.where(PublishingPolicy.id == policy_id)
            policies = list(db.execute(query).scalars().all())

        evaluator = PolicyEvaluator(self.repository)
        evaluated = 0
        auto_published = 0
        requires_approval = 0
        skipped = 0
        results: list[dict[str, Any]] = []

        for policy in policies:
            evaluated += 1
            rules = self.repository.list_publishing_policy_rules(policy.id)
            context = dict(clip_context or {})
            context["account_id"] = policy.account_id
            context["category"] = policy.category

            # Count existing posts today for this account/category (limit check)
            today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
            today_posts = self.repository.list_scheduled_posts(
                workspace_id,
                social_account_id=policy.account_id,
            )
            today_count = sum(
                1
                for p in today_posts
                if p.created_at and p.created_at >= today_start
            )

            allowed, limit_reason = evaluator.check_limits_and_thresholds(
                policy, context, today_count
            )
            if not allowed:
                skipped += 1
                results.append(
                    {
                        "policy_id": policy.id,
                        "category": policy.category,
                        "action": "skip",
                        "reason": limit_reason,
                    }
                )
                continue

            evaluation = evaluator.evaluate(policy, rules, context)
            action = evaluation["action"]

            if action == "auto_publish":
                auto_published += 1
                # Attempt auto-publish via existing publish flow (idempotent)
                # We require a video_url from context; if absent, mark requires_approval
                video_url = context.get("video_url")
                if not video_url:
                    requires_approval += 1
                    results.append(
                        {
                            "policy_id": policy.id,
                            "category": policy.category,
                            "action": "require_approval",
                            "reason": "No video_url provided for auto-publish",
                        }
                    )
                    continue

                idempotency_key = f"autopublish:{policy.id}:{context.get('clip_version_id', 'unknown')}"
                # Check idempotency - skip if already attempted
                existing_attempt = self.repository.get_publishing_attempt_by_idempotency_key(
                    idempotency_key
                )
                if existing_attempt is not None:
                    skipped += 1
                    results.append(
                        {
                            "policy_id": policy.id,
                            "category": policy.category,
                            "action": "skip",
                            "reason": "Already attempted (idempotency)",
                        }
                    )
                    continue

                # Create a scheduled post and publish
                post = self.schedule_post(
                    workspace_id=workspace_id,
                    social_account_id=policy.account_id,
                    category=policy.category,
                    due_at=datetime.now(UTC),
                    clip_version_id=context.get("clip_version_id"),
                    metadata=context.get("metadata", {}),
                    idempotency_key=idempotency_key,
                )
                # Move to scheduled and publish
                self.repository.update_scheduled_post(
                    post.id, workspace_id=workspace_id, state="scheduled"
                )
                try:
                    self.publish_post(
                        post_id=post.id,
                        workspace_id=workspace_id,
                        video_url=video_url,
                        idempotency_key=idempotency_key,
                        caption=context.get("caption", ""),
                        title=context.get("title", ""),
                        description=context.get("description", ""),
                    )
                    results.append(
                        {
                            "policy_id": policy.id,
                            "category": policy.category,
                            "action": "auto_publish",
                            "scheduled_post_id": post.id,
                            "reason": evaluation["reason"],
                        }
                    )
                except PublishingServiceError as exc:
                    results.append(
                        {
                            "policy_id": policy.id,
                            "category": policy.category,
                            "action": "failed",
                            "reason": str(exc),
                            "code": exc.code,
                        }
                    )
            elif action == "require_approval":
                requires_approval += 1
                results.append(
                    {
                        "policy_id": policy.id,
                        "category": policy.category,
                        "action": "require_approval",
                        "reason": evaluation["reason"],
                    }
                )
            else:  # skip
                skipped += 1
                results.append(
                    {
                        "policy_id": policy.id,
                        "category": policy.category,
                        "action": "skip",
                        "reason": evaluation["reason"],
                    }
                )

        return {
            "evaluated_policies": evaluated,
            "auto_published": auto_published,
            "requires_approval": requires_approval,
            "skipped": skipped,
            "results": results,
        }

    # --- PUB-003: Duplicate prevention ---

    def is_duplicate_platform_post(
        self,
        *,
        workspace_id: str,
        social_account_id: str,
        external_post_id: str | None = None,
        request_hash: str | None = None,
    ) -> bool:
        """Check whether a platform post would be a duplicate.

        Checks by external_post_id or request_hash within the workspace.
        """
        if external_post_id:
            existing = self.repository.get_platform_post_by_external_id(external_post_id)
            if existing is not None:
                # Verify it belongs to this workspace via the scheduled post
                if existing.scheduled_post_id:
                    post = self.repository.get_scheduled_post(
                        existing.scheduled_post_id, workspace_id=workspace_id
                    )
                    if post is not None:
                        return True
        if request_hash:
            existing = self.repository.get_publishing_attempt_by_idempotency_key(request_hash)
            if existing is not None:
                post = self.repository.get_scheduled_post(
                    existing.scheduled_post_id, workspace_id=workspace_id
                )
                if post is not None:
                    return True
        return False


class PublishDraftError(PublishingServiceError):
    """Raised when attempting to publish a draft that needs approval first."""