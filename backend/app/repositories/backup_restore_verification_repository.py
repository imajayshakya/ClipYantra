"""BKP-001: Backup restore verification repository.

CRUD for the `backup_restore_verifications` table with workspace isolation.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import BackupRestoreVerification


class BackupRestoreVerificationRepository:
    """Repository for backup restore verification results, scoped by workspace_id."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    def create(self, **kwargs: Any) -> BackupRestoreVerification:
        """Create a new restore verification record."""
        with self.sessions.begin() as db:
            instance = BackupRestoreVerification(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get(
        self,
        verification_id: UUID | str,
        *,
        workspace_id: str | None = None,
    ) -> BackupRestoreVerification | None:
        """Get a verification record by ID, optionally scoped by workspace."""
        if isinstance(verification_id, UUID):
            verification_id = str(verification_id)
        with self.sessions.begin() as db:
            query = select(BackupRestoreVerification).where(
                BackupRestoreVerification.id == verification_id
            )
            if workspace_id is not None:
                query = query.where(
                    BackupRestoreVerification.workspace_id == workspace_id
                )
            result = db.execute(query)
            return result.scalar_one_or_none()

    def update(
        self,
        verification_id: UUID | str,
        *,
        workspace_id: str | None = None,
        **kwargs: Any,
    ) -> BackupRestoreVerification | None:
        """Update a verification record by ID."""
        if isinstance(verification_id, UUID):
            verification_id = str(verification_id)
        with self.sessions.begin() as db:
            query = select(BackupRestoreVerification).where(
                BackupRestoreVerification.id == verification_id
            )
            if workspace_id is not None:
                query = query.where(
                    BackupRestoreVerification.workspace_id == workspace_id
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
        verification_id: UUID | str,
        *,
        workspace_id: str | None = None,
    ) -> bool:
        """Delete a verification record by ID."""
        if isinstance(verification_id, UUID):
            verification_id = str(verification_id)
        with self.sessions.begin() as db:
            query = select(BackupRestoreVerification).where(
                BackupRestoreVerification.id == verification_id
            )
            if workspace_id is not None:
                query = query.where(
                    BackupRestoreVerification.workspace_id == workspace_id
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
        status: str | None = None,
    ) -> list[BackupRestoreVerification]:
        """List verification records for a workspace."""
        with self.sessions.begin() as db:
            query = select(BackupRestoreVerification).where(
                BackupRestoreVerification.workspace_id == workspace_id
            )
            if status is not None:
                query = query.where(BackupRestoreVerification.status == status)
            query = (
                query.order_by(BackupRestoreVerification.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            result = db.execute(query)
            return list(result.scalars().all())

    def count(
        self,
        workspace_id: str,
        *,
        status: str | None = None,
    ) -> int:
        """Count verification records for a workspace."""
        from sqlalchemy import func

        with self.sessions.begin() as db:
            query = select(func.count(BackupRestoreVerification.id)).where(
                BackupRestoreVerification.workspace_id == workspace_id
            )
            if status is not None:
                query = query.where(BackupRestoreVerification.status == status)
            result = db.execute(query)
            return result.scalar_one()

    def get_latest_by_backup(
        self, backup_id: UUID, *, workspace_id: str | None = None
    ) -> BackupRestoreVerification | None:
        """Get the latest verification record for a backup."""
        with self.sessions.begin() as db:
            query = select(BackupRestoreVerification).where(
                BackupRestoreVerification.backup_id == backup_id
            )
            if workspace_id is not None:
                query = query.where(
                    BackupRestoreVerification.workspace_id == workspace_id
                )
            query = query.order_by(BackupRestoreVerification.created_at.desc()).limit(1)
            result = db.execute(query)
            return result.scalar_one_or_none()
