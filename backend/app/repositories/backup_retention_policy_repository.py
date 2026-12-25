"""BKP-001: Backup retention policy repository.

CRUD for the `backup_retention_policies` table with workspace isolation.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import BackupRetentionPolicy


class BackupRetentionPolicyRepository:
    """Repository for backup retention policies, scoped by workspace_id."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    def create(self, **kwargs: Any) -> BackupRetentionPolicy:
        """Create a new retention policy."""
        with self.sessions.begin() as db:
            instance = BackupRetentionPolicy(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get(
        self,
        policy_id: UUID | str,
        *,
        workspace_id: str | None = None,
    ) -> BackupRetentionPolicy | None:
        """Get a retention policy by ID, optionally scoped by workspace."""
        if isinstance(policy_id, UUID):
            policy_id = str(policy_id)
        with self.sessions.begin() as db:
            query = select(BackupRetentionPolicy).where(
                BackupRetentionPolicy.id == policy_id
            )
            if workspace_id is not None:
                query = query.where(
                    BackupRetentionPolicy.workspace_id == workspace_id
                )
            result = db.execute(query)
            return result.scalar_one_or_none()

    def update(
        self,
        policy_id: UUID | str,
        *,
        workspace_id: str | None = None,
        **kwargs: Any,
    ) -> BackupRetentionPolicy | None:
        """Update a retention policy by ID."""
        if isinstance(policy_id, UUID):
            policy_id = str(policy_id)
        with self.sessions.begin() as db:
            query = select(BackupRetentionPolicy).where(
                BackupRetentionPolicy.id == policy_id
            )
            if workspace_id is not None:
                query = query.where(
                    BackupRetentionPolicy.workspace_id == workspace_id
                )
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return None
            for key, value in kwargs.items():
                setattr(instance, key, value)
            db.flush()
            db.refresh(instance)
            return instance

    def delete(
        self,
        policy_id: UUID | str,
        *,
        workspace_id: str | None = None,
    ) -> bool:
        """Delete a retention policy by ID."""
        if isinstance(policy_id, UUID):
            policy_id = str(policy_id)
        with self.sessions.begin() as db:
            query = select(BackupRetentionPolicy).where(
                BackupRetentionPolicy.id == policy_id
            )
            if workspace_id is not None:
                query = query.where(
                    BackupRetentionPolicy.workspace_id == workspace_id
                )
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return False
            db.delete(instance)
            db.flush()
            return True

    def list(
        self,
        workspace_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        is_active: bool | None = None,
    ) -> list[BackupRetentionPolicy]:
        """List retention policies for a workspace."""
        with self.sessions.begin() as db:
            query = select(BackupRetentionPolicy).where(
                BackupRetentionPolicy.workspace_id == workspace_id
            )
            if is_active is not None:
                query = query.where(BackupRetentionPolicy.is_active == is_active)
            query = (
                query.order_by(BackupRetentionPolicy.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            result = db.execute(query)
            return list(result.scalars().all())

    def count(
        self,
        workspace_id: str,
        *,
        is_active: bool | None = None,
    ) -> int:
        """Count retention policies for a workspace."""
        from sqlalchemy import func

        with self.sessions.begin() as db:
            query = select(func.count(BackupRetentionPolicy.id)).where(
                BackupRetentionPolicy.workspace_id == workspace_id
            )
            if is_active is not None:
                query = query.where(BackupRetentionPolicy.is_active == is_active)
            result = db.execute(query)
            return result.scalar_one()

    def list_active(self) -> list[BackupRetentionPolicy]:
        """List all active retention policies across workspaces (for scheduler)."""
        with self.sessions.begin() as db:
            query = select(BackupRetentionPolicy).where(
                BackupRetentionPolicy.is_active == True  # noqa: E712
            )
            result = db.execute(query)
            return list(result.scalars().all())
