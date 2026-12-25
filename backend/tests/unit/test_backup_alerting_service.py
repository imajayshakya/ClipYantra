"""BKP-001 unit tests: backup alerting service (SEC-001 audit integration)."""

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import SecurityAuditLog, Workspace
from app.services.backup_alerting_service import BackupAlertingService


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


def _count_audit_logs(sessions, workspace_id, event_type=None):
    with sessions.begin() as db:
        from sqlalchemy import select
        query = select(SecurityAuditLog).where(SecurityAuditLog.workspace_id == workspace_id)
        if event_type:
            query = query.where(SecurityAuditLog.event_type == event_type)
        return len(list(db.execute(query).scalars().all()))


class TestBackupAlertingService:
    def test_record_backup_failure(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupAlertingService(session_factory=sessions)

        service.record_backup_failure(
            workspace_id=workspace_id,
            backup_id="backup-1",
            error_message="pg_dump failed: connection refused",
        )

        count = _count_audit_logs(sessions, workspace_id, event_type="backup_failure")
        assert count == 1

    def test_record_verification_failure(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupAlertingService(session_factory=sessions)

        service.record_verification_failure(
            workspace_id=workspace_id,
            backup_id="backup-1",
            verification_id="verification-1",
            error_message="checksum mismatch",
        )

        count = _count_audit_logs(sessions, workspace_id, event_type="backup_verification_failure")
        assert count == 1

    def test_record_backup_success(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupAlertingService(session_factory=sessions)

        service.record_backup_success(
            workspace_id=workspace_id,
            backup_id="backup-1",
            backup_type="full",
        )

        count = _count_audit_logs(sessions, workspace_id, event_type="backup_success")
        assert count == 1

    def test_record_retention_prune(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupAlertingService(session_factory=sessions)

        service.record_retention_prune(
            workspace_id=workspace_id,
            pruned_count=3,
            pruned_backup_ids=["b-1", "b-2", "b-3"],
        )

        count = _count_audit_logs(sessions, workspace_id, event_type="backup_retention_prune")
        assert count == 1

    def test_workspace_isolation(self, sessions):
        _seed_workspace(sessions, "ws-a")
        _seed_workspace(sessions, "ws-b")
        service = BackupAlertingService(session_factory=sessions)

        service.record_backup_failure(
            workspace_id="ws-a",
            backup_id="backup-a",
            error_message="test error",
        )

        count_a = _count_audit_logs(sessions, "ws-a", event_type="backup_failure")
        count_b = _count_audit_logs(sessions, "ws-b", event_type="backup_failure")
        assert count_a == 1
        assert count_b == 0
