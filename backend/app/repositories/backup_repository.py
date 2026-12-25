"""BKP-001: Backup repository.

CRUD for the `backups` table with workspace isolation.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Backup


class BackupRepository:
    """Repository for backup job records, scoped by workspace_id."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    def create(self, **kwargs: Any) -> Backup:
        """Create a new backup record."""
        with self.sessions.begin() as db:
            instance = Backup(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get(
        self, backup_id: UUID | str, *, workspace_id: str | None = None
    ) -> Backup | None:
        """Get a backup by ID, optionally scoped by workspace."""
        # Normalize UUID to str so String(36) column comparison works in SQLite
        if isinstance(backup_id, UUID):
            backup_id = str(backup_id)
        with self.sessions.begin() as db:
            query = select(Backup).where(Backup.id == backup_id)
            if workspace_id is not None:
                query = query.where(Backup.workspace_id == workspace_id)
            result = db.execute(query)
            return result.scalar_one_or_none()

    def update(
        self,
        backup_id: UUID,
        *,
        workspace_id: str | None = None,
        **kwargs: Any,
    ) -> Backup | None:
        """Update a backup record by ID."""
        with self.sessions.begin() as db:
            query = select(Backup).where(Backup.id == backup_id)
            if workspace_id is not None:
                query = query.where(Backup.workspace_id == workspace_id)
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return None
            for key, value in kwargs.items():
                setattr(instance, key, value)
            db.flush()
            db.refresh(instance)
            return instance

    def delete(
        self, backup_id: UUID, *, workspace_id: str | None = None
    ) -> bool:
        """Delete a backup record by ID, optionally scoped by workspace."""
        with self.sessions.begin() as db:
            query = select(Backup).where(Backup.id == backup_id)
            if workspace_id is not None:
                query = query.where(Backup.workspace_id == workspace_id)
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
        backup_type: str | None = None,
        status: str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
    ) -> list[Backup]:
        """List backups for a workspace with optional filters and pagination."""
        with self.sessions.begin() as db:
            query = select(Backup).where(Backup.workspace_id == workspace_id)
            if backup_type is not None:
                query = query.where(Backup.backup_type == backup_type)
            if status is not None:
                query = query.where(Backup.status == status)
            if created_from is not None:
                query = query.where(Backup.created_at >= created_from)
            if created_to is not None:
                query = query.where(Backup.created_at <= created_to)
            query = (
                query.order_by(Backup.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            result = db.execute(query)
            return list(result.scalars().all())

    def count(
        self,
        workspace_id: str,
        *,
        backup_type: str | None = None,
        status: str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
    ) -> int:
        """Count backups for a workspace with optional filters."""
        with self.sessions.begin() as db:
            query = select(func.count(Backup.id)).where(
                Backup.workspace_id == workspace_id
            )
            if backup_type is not None:
                query = query.where(Backup.backup_type == backup_type)
            if status is not None:
                query = query.where(Backup.status == status)
            if created_from is not None:
                query = query.where(Backup.created_at >= created_from)
            if created_to is not None:
                query = query.where(Backup.created_at <= created_to)
            result = db.execute(query)
            return result.scalar_one()

    def get_latest_successful(
        self, workspace_id: str
    ) -> Backup | None:
        """Get the most recent successful backup for a workspace."""
        with self.sessions.begin() as db:
            query = (
                select(Backup)
                .where(Backup.workspace_id == workspace_id)
                .where(Backup.status == "success")
                .order_by(Backup.completed_at.desc().nulls_last())
                .limit(1)
            )
            result = db.execute(query)
            return result.scalar_one_or_none()

    def count_failures_since(
        self,
        workspace_id: str,
        since: datetime,
    ) -> int:
        """Count failed backups for a workspace since a given time."""
        with self.sessions.begin() as db:
            query = select(func.count(Backup.id)).where(
                Backup.workspace_id == workspace_id,
                Backup.status == "failed",
                Backup.created_at >= since,
            )
            result = db.execute(query)
            return result.scalar_one()

    def get_expired_backups(
        self,
        *,
        max_age_days: int,
        daily_count: int,
        weekly_count: int,
        monthly_count: int,
    ) -> list[Backup]:
        """Return backups eligible for pruning per retention policy.

        Keeps the most recent `daily_count` daily, `weekly_count` weekly and
        `monthly_count` monthly backups; anything older than max_age_days or
        beyond the kept counts is returned for pruning.
        """
        with self.sessions.begin() as db:
            query = (
                select(Backup)
                .where(Backup.status == "success")
                .order_by(Backup.created_at.desc())
            )
            result = db.execute(query)
            all_backups = list(result.scalars().all())

        # Pruning logic: keep newest daily_count daily, weekly_count weekly,
        # monthly_count monthly; prune the rest beyond max_age_days.
        from datetime import timedelta

        cutoff = datetime.now().astimezone() - timedelta(days=max_age_days)
        to_prune: list[Backup] = []
        seen_dates: set[str] = set()
        daily_kept = 0
        weekly_kept = 0
        monthly_kept = 0

        for backup in all_backups:
            created = backup.created_at
            if created.tzinfo is None:
                from datetime import timezone as _tz

                created = created.replace(tzinfo=_tz.utc)
            date_key = created.date().isoformat()
            week_key = f"{created.year}-W{created.isocalendar()[1]}"
            month_key = created.strftime("%Y-%m")

            if created < cutoff:
                to_prune.append(backup)
                continue

            if date_key not in seen_dates:
                seen_dates.add(date_key)
                if daily_kept < daily_count:
                    daily_kept += 1
                    continue
                to_prune.append(backup)
                continue

            if weekly_kept < weekly_count:
                weekly_kept += 1
                continue
            to_prune.append(backup)

            if monthly_kept < monthly_count:
                monthly_kept += 1
                continue
            to_prune.append(backup)

        return to_prune
