"""BKP-001 unit tests: backup restore service."""

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import Backup, Workspace
from app.services.backup_restore_service import BackupRestoreService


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


def _mock_celery_delay():
    return patch(
        "app.workers.backup_tasks.run_restore_verification.delay",
        return_value=MagicMock(id="task-456"),
    )


def _make_successful_backup(sessions, workspace_id, backup_id="backup-1"):
    with sessions.begin() as db:
        db.add(Backup(
            id=backup_id,
            workspace_id=workspace_id,
            backup_type="full",
            status="success",
            file_path=f"backups/{workspace_id}/{backup_id}",
            checksum="abc123",
            created_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
            updated_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
        ))
    return backup_id


class TestBackupRestoreService:
    def test_initiate_restore_success(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupRestoreService(session_factory=sessions)
        backup_id = _make_successful_backup(sessions, workspace_id)

        with _mock_celery_delay():
            result = service.initiate_restore(
                workspace_id=workspace_id,
                backup_id=backup_id,
                restore_media=True,
                restore_config=True,
            )
        assert result["restore_id"] is not None
        assert result["backup_id"] == backup_id
        assert result["status"] == "pending"

    def test_initiate_restore_backup_not_found(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupRestoreService(session_factory=sessions)

        with pytest.raises(ValueError, match="not found"):
            service.initiate_restore(
                workspace_id=workspace_id,
                backup_id="nonexistent",
            )

    def test_initiate_restore_workspace_isolation(self, sessions):
        _seed_workspace(sessions, "ws-a")
        _seed_workspace(sessions, "ws-b")
        service = BackupRestoreService(session_factory=sessions)
        _make_successful_backup(sessions, "ws-a", backup_id="backup-a")

        with pytest.raises(ValueError, match="not in workspace"):
            service.initiate_restore(
                workspace_id="ws-b",
                backup_id="backup-a",
            )

    def test_initiate_restore_not_restorable(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupRestoreService(session_factory=sessions)

        # Create a failed backup
        with sessions.begin() as db:
            db.add(Backup(
                id="backup-failed",
                workspace_id=workspace_id,
                backup_type="full",
                status="failed",
                created_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
                updated_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
            ))

        with pytest.raises(ValueError, match="not in a restorable state"):
            service.initiate_restore(
                workspace_id=workspace_id,
                backup_id="backup-failed",
            )

    def test_stream_backup_artifact_not_found(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupRestoreService(session_factory=sessions)

        with pytest.raises(FileNotFoundError):
            service.stream_backup_artifact(
                workspace_id=workspace_id,
                backup_id="nonexistent",
            )
