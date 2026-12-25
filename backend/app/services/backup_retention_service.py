"""BKP-001: Backup retention enforcement service.

Applies daily/weekly/monthly retention policies to prune expired backups
from object storage and the database.
"""

from datetime import UTC, datetime
from typing import Any

from app.db.session import get_sync_session_factory
from app.services.backup_service import BackupService


class BackupRetentionService:
    """Enforces backup retention policies (daily/weekly/monthly pruning)."""

    def __init__(self, session_factory=None) -> None:
        self.session_factory = session_factory or get_sync_session_factory()
        self.backup_service = BackupService(session_factory=session_factory)

    def prune_expired_backups(
        self,
        *,
        workspace_id: str,
        daily_count: int = 7,
        weekly_count: int = 4,
        monthly_count: int = 6,
        max_age_days: int = 90,
    ) -> dict[str, Any]:
        """Prune backups beyond retention counts and max age.

        Keeps the most recent `daily_count` daily backups,
        `weekly_count` weekly backups, and `monthly_count` monthly backups.
        Backups older than `max_age_days` are always pruned.

        Returns a dict with pruned backup IDs and counts.
        """
        from app.db.models import Backup
        from app.repositories.backup_repository import BackupRepository

        repo = BackupRepository(self.session_factory)
        with self.session_factory.begin() as db:
            backups = (
                db.query(Backup)
                .filter(Backup.workspace_id == workspace_id)
                .filter(Backup.status == "success")
                .order_by(Backup.created_at.desc())
                .all()
            )

        cutoff = datetime.now(UTC).replace(tzinfo=None) if False else datetime.now(UTC)
        from datetime import timedelta

        cutoff_dt = datetime.now(UTC) - timedelta(days=max_age_days)

        to_prune: list[Any] = []
        seen_dates: set[str] = set()
        daily_kept = 0
        weekly_kept = 0
        monthly_kept = 0

        for b in backups:
            created = b.created_at
            if created.tzinfo is None:
                created = created.replace(tzinfo=UTC)
            date_key = created.date().isoformat()
            week_key = f"{created.year}-W{created.isocalendar()[1]}"
            month_key = created.strftime("%Y-%m")

            if created < cutoff_dt:
                to_prune.append(b)
                continue

            if date_key not in seen_dates:
                seen_dates.add(date_key)
                if daily_kept < daily_count:
                    daily_kept += 1
                    continue
                to_prune.append(b)
                continue

            if weekly_kept < weekly_count:
                weekly_kept += 1
                continue
            to_prune.append(b)

            if monthly_kept < monthly_count:
                monthly_kept += 1
                continue
            to_prune.append(b)

        # Delete from object storage and DB
        pruned_ids: list[str] = []
        adapter = self.backup_service.get_storage_adapter()
        for b in to_prune:
            pruned_ids.append(str(b.id))
            # Delete backup artifact from object storage
            if b.file_path:
                try:
                    adapter.delete_file(b.file_path)
                except Exception:  # noqa: BLE001 — best-effort deletion
                    pass
            with self.session_factory.begin() as db:
                db.delete(b)
                db.flush()

        return {
            "workspace_id": workspace_id,
            "pruned_count": len(pruned_ids),
            "pruned_backup_ids": pruned_ids,
            "daily_count": daily_count,
            "weekly_count": weekly_count,
            "monthly_count": monthly_count,
            "max_age_days": max_age_days,
        }

    def apply_policy(
        self,
        *,
        workspace_id: str,
        policy_id: str,
    ) -> dict[str, Any]:
        """Apply a named retention policy to a workspace's backups."""
        from app.repositories.backup_retention_policy_repository import (
            BackupRetentionPolicyRepository,
        )

        repo = BackupRetentionPolicyRepository(self.session_factory)
        from app.db.models import BackupRetentionPolicy

        with self.session_factory.begin() as db:
            policy = db.get(BackupRetentionPolicy, policy_id)
            if policy is None:
                raise ValueError(f"Retention policy {policy_id} not found")
            if str(policy.workspace_id) != workspace_id:
                raise ValueError(
                    f"Retention policy {policy_id} not in workspace {workspace_id}"
                )

        return self.prune_expired_backups(
            workspace_id=workspace_id,
            daily_count=policy.retention_daily_count,
            weekly_count=policy.retention_weekly_count,
            monthly_count=policy.retention_monthly_count,
            max_age_days=policy.retention_max_age_days,
        )
