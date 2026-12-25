"""BKP-001 unit tests: backup retention service."""

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import Backup, BackupRetentionPolicy, Workspace
from app.services.backup_retention_service import BackupRetentionService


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
        bind=engine,
        class_=Session,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )
    return factory


def _seed_workspace(sessions, workspace_id="ws-1"):
    with sessions.begin() as db:
        db.add(Workspace(id=workspace_id, name="Test Workspace"))
    return workspace_id


def _make_backups(sessions, workspace_id, count=5):
    ids = []
    base = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
    for i in range(count):
        bid = f"backup-{i}"
        ids.append(bid)
        with sessions.begin() as db:
            db.add(Backup(
                id=bid,
                workspace_id=workspace_id,
                backup_type="full",
                status="success",
                file_path=f"backups/{workspace_id}/{bid}",
                checksum=f"checksum-{i}",
                created_at=base.replace(day=20 + i),
                updated_at=base.replace(day=20 + i),
            ))
    return ids


def _make_policy(sessions, workspace_id, policy_id="policy-1", **overrides):
    with sessions.begin() as db:
        db.add(BackupRetentionPolicy(
            id=policy_id,
            workspace_id=workspace_id,
            name="Test Policy",
            schedule_cron="0 2 * * *",
            retention_daily_count=2,
            retention_weekly_count=1,
            retention_monthly_count=1,
            retention_max_age_days=5,
            is_active=True,
            created_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
            updated_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
            **overrides,
        ))
    return policy_id


class TestBackupRetentionService:
    def test_prune_expired_backups_removes_old(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupRetentionService(session_factory=sessions)
        _make_backups(sessions, workspace_id, count=10)

        result = service.prune_expired_backups(
            workspace_id=workspace_id,
            daily_count=2,
            weekly_count=1,
            monthly_count=1,
            max_age_days=5,
        )
        assert "pruned_count" in result
        assert "pruned_backup_ids" in result
        assert result["workspace_id"] == workspace_id
        # At least some backups older than max_age_days should be pruned
        assert result["pruned_count"] > 0

    def test_apply_policy_not_found(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupRetentionService(session_factory=sessions)

        with pytest.raises(ValueError, match="not found"):
            service.apply_policy(workspace_id=workspace_id, policy_id="nonexistent")

    def test_apply_policy_workspace_isolation(self, sessions):
        _seed_workspace(sessions, "ws-a")
        _seed_workspace(sessions, "ws-b")
        service = BackupRetentionService(session_factory=sessions)
        _make_policy(sessions, "ws-a", policy_id="policy-a")

        with pytest.raises(ValueError, match="not in workspace"):
            service.apply_policy(workspace_id="ws-b", policy_id="policy-a")

    def test_apply_policy_success(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupRetentionService(session_factory=sessions)
        _make_backups(sessions, workspace_id, count=10)
        _make_policy(sessions, workspace_id, policy_id="policy-1")

        result = service.apply_policy(workspace_id=workspace_id, policy_id="policy-1")
        assert result["workspace_id"] == workspace_id
        assert "pruned_count" in result
