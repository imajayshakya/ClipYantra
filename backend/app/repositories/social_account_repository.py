"""PUB-001 Social Account Repository.

Repository for social_accounts, oauth_credentials, and publishing_policies tables.
All queries are scoped by workspace_id for tenant isolation.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import BaseModel
from app.db.models import OAuthCredential, PublishingPolicy, SocialAccount


class SocialAccountRepository:
    """Repository for social account, OAuth credential, and publishing policy entities."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    # --- Social Accounts ---

    def create_social_account(self, **kwargs: Any) -> SocialAccount:
        with self.sessions.begin() as db:
            instance = SocialAccount(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get_social_account_by_id(
        self, account_id: UUID, *, workspace_id: str | None = None
    ) -> SocialAccount | None:
        with self.sessions.begin() as db:
            query = select(SocialAccount).where(SocialAccount.id == account_id)
            if workspace_id is not None:
                query = query.where(SocialAccount.workspace_id == workspace_id)
            result = db.execute(query)
            return result.scalar_one_or_none()

    def get_social_account_by_platform_account(
        self,
        workspace_id: str,
        platform: str,
        platform_account_id: str,
    ) -> SocialAccount | None:
        with self.sessions.begin() as db:
            query = select(SocialAccount).where(
                SocialAccount.workspace_id == workspace_id,
                SocialAccount.platform == platform,
                SocialAccount.platform_account_id == platform_account_id,
            )
            result = db.execute(query)
            return result.scalar_one_or_none()

    def update_social_account(
        self, account_id: UUID, *, workspace_id: str | None = None, **kwargs: Any
    ) -> SocialAccount | None:
        with self.sessions.begin() as db:
            query = select(SocialAccount).where(SocialAccount.id == account_id)
            if workspace_id is not None:
                query = query.where(SocialAccount.workspace_id == workspace_id)
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return None
            for key, value in kwargs.items():
                setattr(instance, key, value)
            db.flush()
            db.refresh(instance)
            return instance

    def delete_social_account(
        self, account_id: UUID, *, workspace_id: str | None = None
    ) -> bool:
        with self.sessions.begin() as db:
            instance = self.get_social_account_by_id(account_id, workspace_id=workspace_id)
            if instance is None:
                return False
            db.delete(instance)
            db.flush()
            return True

    def list_social_accounts(
        self,
        workspace_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        platform: str | None = None,
        status: str | None = None,
    ) -> list[SocialAccount]:
        with self.sessions.begin() as db:
            query = select(SocialAccount).where(SocialAccount.workspace_id == workspace_id)
            if platform is not None:
                query = query.where(SocialAccount.platform == platform)
            if status is not None:
                query = query.where(SocialAccount.status == status)
            query = query.order_by(SocialAccount.connected_at.desc()).offset(skip).limit(limit)
            result = db.execute(query)
            return list(result.scalars().all())

    def count_social_accounts(
        self,
        workspace_id: str,
        *,
        platform: str | None = None,
        status: str | None = None,
    ) -> int:
        with self.sessions.begin() as db:
            query = select(func.count(SocialAccount.id)).where(
                SocialAccount.workspace_id == workspace_id
            )
            if platform is not None:
                query = query.where(SocialAccount.platform == platform)
            if status is not None:
                query = query.where(SocialAccount.status == status)
            result = db.execute(query)
            return result.scalar_one()

    # --- OAuth Credentials ---

    def create_oauth_credential(self, **kwargs: Any) -> OAuthCredential:
        with self.sessions.begin() as db:
            instance = OAuthCredential(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get_oauth_credential_by_account(
        self, social_account_id: UUID
    ) -> OAuthCredential | None:
        with self.sessions.begin() as db:
            query = select(OAuthCredential).where(
                OAuthCredential.social_account_id == social_account_id
            )
            result = db.execute(query)
            return result.scalar_one_or_none()

    def update_oauth_credential(
        self, social_account_id: UUID, **kwargs: Any
    ) -> OAuthCredential | None:
        with self.sessions.begin() as db:
            instance = self.get_oauth_credential_by_account(social_account_id)
            if instance is None:
                return None
            for key, value in kwargs.items():
                setattr(instance, key, value)
            db.flush()
            db.refresh(instance)
            return instance

    def delete_oauth_credential(self, social_account_id: UUID) -> bool:
        with self.sessions.begin() as db:
            instance = self.get_oauth_credential_by_account(social_account_id)
            if instance is None:
                return False
            db.delete(instance)
            db.flush()
            return True

    # --- Publishing Policies ---

    def create_publishing_policy(self, **kwargs: Any) -> PublishingPolicy:
        with self.sessions.begin() as db:
            instance = PublishingPolicy(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get_publishing_policy(
        self, policy_id: UUID, *, workspace_id: str | None = None
    ) -> PublishingPolicy | None:
        with self.sessions.begin() as db:
            query = select(PublishingPolicy).where(PublishingPolicy.id == policy_id)
            if workspace_id is not None:
                query = query.where(PublishingPolicy.workspace_id == workspace_id)
            result = db.execute(query)
            return result.scalar_one_or_none()

    def get_publishing_policy_by_account_category(
        self,
        account_id: UUID,
        category: str,
        *,
        workspace_id: str | None = None,
    ) -> PublishingPolicy | None:
        with self.sessions.begin() as db:
            query = select(PublishingPolicy).where(
                PublishingPolicy.account_id == account_id,
                PublishingPolicy.category == category,
            )
            if workspace_id is not None:
                query = query.where(PublishingPolicy.workspace_id == workspace_id)
            result = db.execute(query)
            return result.scalar_one_or_none()

    def update_publishing_policy(
        self, policy_id: UUID, *, workspace_id: str | None = None, **kwargs: Any
    ) -> PublishingPolicy | None:
        with self.sessions.begin() as db:
            query = select(PublishingPolicy).where(PublishingPolicy.id == policy_id)
            if workspace_id is not None:
                query = query.where(PublishingPolicy.workspace_id == workspace_id)
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return None
            for key, value in kwargs.items():
                setattr(instance, key, value)
            db.flush()
            db.refresh(instance)
            return instance

    def list_publishing_policies(
        self,
        workspace_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        account_id: UUID | None = None,
        category: str | None = None,
    ) -> list[PublishingPolicy]:
        with self.sessions.begin() as db:
            query = select(PublishingPolicy).where(PublishingPolicy.workspace_id == workspace_id)
            if account_id is not None:
                query = query.where(PublishingPolicy.account_id == account_id)
            if category is not None:
                query = query.where(PublishingPolicy.category == category)
            query = query.order_by(PublishingPolicy.created_at.desc()).offset(skip).limit(limit)
            result = db.execute(query)
            return list(result.scalars().all())

    def count_publishing_policies(
        self,
        workspace_id: str,
        *,
        account_id: UUID | None = None,
        category: str | None = None,
    ) -> int:
        with self.sessions.begin() as db:
            query = select(func.count(PublishingPolicy.id)).where(
                PublishingPolicy.workspace_id == workspace_id
            )
            if account_id is not None:
                query = query.where(PublishingPolicy.account_id == account_id)
            if category is not None:
                query = query.where(PublishingPolicy.category == category)
            result = db.execute(query)
            return result.scalar_one()
