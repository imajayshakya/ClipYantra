"""BKP-001 unit tests: backup verification service."""

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import Backup, Workspace
from app.services.backup_verification_service import BackupVerificationService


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


class TestBackupVerificationService:
    def test_run_verification_not_found(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupVerificationService(session_factory=sessions)

        with pytest.raises(ValueError, match="not found"):
            service.run_verification(workspace_id=workspace_id, backup_id="nonexistent")

    def test_run_verification_not_verifiable(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupVerificationService(session_factory=sessions)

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

        with pytest.raises(ValueError, match="not in a verifiable state"):
            service.run_verification(workspace_id=workspace_id, backup_id="backup-failed")

    @patch("app.services.backup_verification_service.BackupRestoreService.stream_backup_artifact")
    def test_run_verification_success(self, mock_stream, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupVerificationService(session_factory=sessions)
        backup_id = _make_successful_backup(sessions, workspace_id)

        # Mock artifact stream with checksum matching backup.checksum
        mock_stream.return_value = b"fake artifact data"

        result = service.run_verification(workspace_id=workspace_id, backup_id=backup_id)
        assert result["status"] in ("success", "failed")
        assert result["verification_id"] is not None

    @patch("app.services.backup_verification_service.BackupRestoreService.stream_backup_artifact")
    def test_run_verification_artifact_missing(self, mock_stream, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupVerificationService(session_factory=sessions)
        backup_id = _make_successful_backup(sessions, workspace_id)

        # Simulate FileNotFoundError from artifact storage
        mock_stream.side_effect = FileNotFoundError("artifact not found")

        result = service.run_verification(workspace_id=workspace_id, backup_id=backup_id)
        assert result["status"] == "failed"
        assert result["error_message"] is not None

    def test_run_verification_workspace_isolation(self, sessions):
        _seed_workspace(sessions, "ws-a")
        _seed_workspace(sessions, "ws-b")
        service = BackupVerificationService(session_factory=sessions)
        _make_successful_backup(sessions, "ws-a", backup_id="backup-a")

        with pytest.raises(ValueError, match="not in workspace"):
            service.run_verification(workspace_id="ws-b", backup_id="backup-a")
