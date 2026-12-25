"""PUB-002 Publishing Repository.

Repository for scheduled_posts, publishing_attempts, and platform_posts tables.
All queries are scoped by workspace_id for tenant isolation.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import (
    PlatformPost,
    PublishingAttempt,
    PublishingPolicy,
    PublishingPolicyRule,
    PublishingSchedule,
    ScheduledPost,
)


class PublishingRepository:
    """Repository for scheduled posts, publishing attempts, and platform posts."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    # --- Scheduled Posts ---

    def create_scheduled_post(self, **kwargs: Any) -> ScheduledPost:
        with self.sessions.begin() as db:
            instance = ScheduledPost(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get_scheduled_post(
        self, post_id: UUID, *, workspace_id: str | None = None
    ) -> ScheduledPost | None:
        with self.sessions.begin() as db:
            query = select(ScheduledPost).where(ScheduledPost.id == post_id)
            if workspace_id is not None:
                query = query.where(ScheduledPost.workspace_id == workspace_id)
            result = db.execute(query)
            return result.scalar_one_or_none()

    def get_scheduled_post_with_relations(
        self, post_id: UUID, *, workspace_id: str | None = None
    ) -> ScheduledPost | None:
        """Get a scheduled post with its attempts and platform post loaded."""
        from sqlalchemy.orm import joinedload

        with self.sessions.begin() as db:
            query = (
                select(ScheduledPost)
                .options(
                    joinedload(ScheduledPost.attempts),
                    joinedload(ScheduledPost.platform_post),
                )
                .where(ScheduledPost.id == post_id)
            )
            if workspace_id is not None:
                query = query.where(ScheduledPost.workspace_id == workspace_id)
            result = db.execute(query)
            return result.unique().scalar_one_or_none()

    def update_scheduled_post(
        self,
        post_id: UUID,
        *,
        workspace_id: str | None = None,
        **kwargs: Any,
    ) -> ScheduledPost | None:
        with self.sessions.begin() as db:
            query = select(ScheduledPost).where(ScheduledPost.id == post_id)
            if workspace_id is not None:
                query = query.where(ScheduledPost.workspace_id == workspace_id)
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return None
            for key, value in kwargs.items():
                setattr(instance, key, value)
            db.flush()
            db.refresh(instance)
            return instance

    def list_scheduled_posts(
        self,
        workspace_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        state: str | None = None,
        social_account_id: UUID | None = None,
    ) -> list[ScheduledPost]:
        with self.sessions.begin() as db:
            query = select(ScheduledPost).where(
                ScheduledPost.workspace_id == workspace_id
            )
            if state is not None:
                query = query.where(ScheduledPost.state == state)
            if social_account_id is not None:
                query = query.where(ScheduledPost.social_account_id == social_account_id)
            query = (
                query.order_by(ScheduledPost.due_at.asc())
                .offset(skip)
                .limit(limit)
            )
            result = db.execute(query)
            return list(result.scalars().all())

    def count_scheduled_posts(
        self,
        workspace_id: str,
        *,
        state: str | None = None,
        social_account_id: UUID | None = None,
    ) -> int:
        with self.sessions.begin() as db:
            query = select(func.count(ScheduledPost.id)).where(
                ScheduledPost.workspace_id == workspace_id
            )
            if state is not None:
                query = query.where(ScheduledPost.state == state)
            if social_account_id is not None:
                query = query.where(ScheduledPost.social_account_id == social_account_id)
            result = db.execute(query)
            return result.scalar_one()

    # --- Publishing Attempts ---

    def create_publishing_attempt(self, **kwargs: Any) -> PublishingAttempt:
        with self.sessions.begin() as db:
            instance = PublishingAttempt(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get_publishing_attempt_by_idempotency_key(
        self, idempotency_key: str
    ) -> PublishingAttempt | None:
        with self.sessions.begin() as db:
            query = select(PublishingAttempt).where(
                PublishingAttempt.idempotency_key == idempotency_key
            )
            result = db.execute(query)
            return result.scalar_one_or_none()

    def get_publishing_attempts_for_post(
        self, scheduled_post_id: UUID
    ) -> list[PublishingAttempt]:
        with self.sessions.begin() as db:
            query = select(PublishingAttempt).where(
                PublishingAttempt.scheduled_post_id == scheduled_post_id
            )
            query = query.order_by(PublishingAttempt.created_at.desc())
            result = db.execute(query)
            return list(result.scalars().all())

    def update_publishing_attempt(
        self,
        attempt_id: UUID,
        **kwargs: Any,
    ) -> PublishingAttempt | None:
        with self.sessions.begin() as db:
            query = select(PublishingAttempt).where(PublishingAttempt.id == attempt_id)
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return None
            for key, value in kwargs.items():
                setattr(instance, key, value)
            db.flush()
            db.refresh(instance)
            return instance

    # --- Platform Posts ---

    def create_platform_post(self, **kwargs: Any) -> PlatformPost:
        with self.sessions.begin() as db:
            instance = PlatformPost(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get_platform_post_by_scheduled_post(
        self, scheduled_post_id: UUID
    ) -> PlatformPost | None:
        with self.sessions.begin() as db:
            query = select(PlatformPost).where(
                PlatformPost.scheduled_post_id == scheduled_post_id
            )
            result = db.execute(query)
            return result.scalar_one_or_none()

    def get_platform_post_by_external_id(
        self, external_post_id: str
    ) -> PlatformPost | None:
        with self.sessions.begin() as db:
            query = select(PlatformPost).where(
                PlatformPost.external_post_id == external_post_id
            )
            result = db.execute(query)
            return result.scalar_one_or_none()

    # --- Publishing Schedules ---

    def create_publishing_schedule(self, **kwargs: Any) -> PublishingSchedule:
        with self.sessions.begin() as db:
            instance = PublishingSchedule(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get_publishing_schedule(
        self, schedule_id: UUID, *, workspace_id: str | None = None
    ) -> PublishingSchedule | None:
        with self.sessions.begin() as db:
            query = select(PublishingSchedule).where(PublishingSchedule.id == schedule_id)
            if workspace_id is not None:
                query = query.where(PublishingSchedule.workspace_id == workspace_id)
            result = db.execute(query)
            return result.scalar_one_or_none()

    def update_publishing_schedule(
        self,
        schedule_id: UUID,
        *,
        workspace_id: str | None = None,
        **kwargs: Any,
    ) -> PublishingSchedule | None:
        with self.sessions.begin() as db:
            query = select(PublishingSchedule).where(PublishingSchedule.id == schedule_id)
            if workspace_id is not None:
                query = query.where(PublishingSchedule.workspace_id == workspace_id)
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return None
            for key, value in kwargs.items():
                setattr(instance, key, value)
            db.flush()
            db.refresh(instance)
            return instance

    def delete_publishing_schedule(
        self, schedule_id: UUID, *, workspace_id: str | None = None
    ) -> bool:
        with self.sessions.begin() as db:
            query = select(PublishingSchedule).where(PublishingSchedule.id == schedule_id)
            if workspace_id is not None:
                query = query.where(PublishingSchedule.workspace_id == workspace_id)
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return False
            db.delete(instance)
            db.flush()
            return True

    def list_publishing_schedules(
        self,
        workspace_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        state: str | None = None,
        social_account_id: UUID | None = None,
    ) -> list[PublishingSchedule]:
        with self.sessions.begin() as db:
            query = select(PublishingSchedule).where(
                PublishingSchedule.workspace_id == workspace_id
            )
            if state is not None:
                query = query.where(PublishingSchedule.state == state)
            if social_account_id is not None:
                query = query.where(PublishingSchedule.social_account_id == social_account_id)
            query = (
                query.order_by(PublishingSchedule.next_run_at.asc().nulls_last())
                .offset(skip)
                .limit(limit)
            )
            result = db.execute(query)
            return list(result.scalars().all())

    def count_publishing_schedules(
        self,
        workspace_id: str,
        *,
        state: str | None = None,
        social_account_id: UUID | None = None,
    ) -> int:
        with self.sessions.begin() as db:
            query = select(func.count(PublishingSchedule.id)).where(
                PublishingSchedule.workspace_id == workspace_id
            )
            if state is not None:
                query = query.where(PublishingSchedule.state == state)
            if social_account_id is not None:
                query = query.where(PublishingSchedule.social_account_id == social_account_id)
            result = db.execute(query)
            return result.scalar_one()

    def list_due_schedules(self, *, now: datetime) -> list[PublishingSchedule]:
        """Return active schedules whose next_run_at is due (<= now)."""
        with self.sessions.begin() as db:
            query = (
                select(PublishingSchedule)
                .where(PublishingSchedule.state == "active")
                .where(PublishingSchedule.next_run_at <= now)
                .order_by(PublishingSchedule.next_run_at.asc())
            )
            result = db.execute(query)
            return list(result.scalars().all())

    # --- Publishing Policy Rules ---

    def create_publishing_policy_rule(self, **kwargs: Any) -> PublishingPolicyRule:
        with self.sessions.begin() as db:
            instance = PublishingPolicyRule(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get_publishing_policy_rule(
        self, rule_id: UUID
    ) -> PublishingPolicyRule | None:
        with self.sessions.begin() as db:
            query = select(PublishingPolicyRule).where(PublishingPolicyRule.id == rule_id)
            result = db.execute(query)
            return result.scalar_one_or_none()

    def list_publishing_policy_rules(
        self, policy_id: UUID
    ) -> list[PublishingPolicyRule]:
        with self.sessions.begin() as db:
            query = (
                select(PublishingPolicyRule)
                .where(PublishingPolicyRule.policy_id == policy_id)
                .order_by(PublishingPolicyRule.priority.desc(), PublishingPolicyRule.created_at.asc())
            )
            result = db.execute(query)
            return list(result.scalars().all())

    def update_publishing_policy_rule(
        self, rule_id: UUID, **kwargs: Any
    ) -> PublishingPolicyRule | None:
        with self.sessions.begin() as db:
            query = select(PublishingPolicyRule).where(PublishingPolicyRule.id == rule_id)
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return None
            for key, value in kwargs.items():
                setattr(instance, key, value)
            db.flush()
            db.refresh(instance)
            return instance

    def delete_publishing_policy_rule(self, rule_id: UUID) -> bool:
        with self.sessions.begin() as db:
            query = select(PublishingPolicyRule).where(PublishingPolicyRule.id == rule_id)
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return False
            db.delete(instance)
            db.flush()
            return True
