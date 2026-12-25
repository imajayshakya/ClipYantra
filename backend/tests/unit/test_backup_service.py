"""BKP-001 unit tests: backup service orchestration."""

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import Backup, Workspace
from app.services.backup_service import BackupService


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
        "app.workers.backup_tasks.run_backup_task.delay",
        return_value=MagicMock(id="task-123"),
    )


class TestBackupService:
    def test_create_backup_pending(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupService(session_factory=sessions)

        with _mock_celery_delay():
            result = service.create_backup(workspace_id=workspace_id, backup_type="full")
        assert result["backup_id"] is not None
        assert result["workspace_id"] == workspace_id
        assert result["backup_type"] == "full"
        assert result["status"] == "pending"

        # Verify backup record was created
        with sessions.begin() as db:
            backup = db.get(Backup, result["backup_id"])
            assert backup is not None
            assert backup.status == "pending"

    def test_create_backup_with_retention_policy(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupService(session_factory=sessions)

        with _mock_celery_delay():
            result = service.create_backup(
                workspace_id=workspace_id,
                backup_type="db_only",
                retention_policy_id="policy-123",
            )
        assert result["backup_type"] == "db_only"

        with sessions.begin() as db:
            backup = db.get(Backup, result["backup_id"])
            assert backup.retention_policy_id == "policy-123"

    def test_create_backup_defaults_to_full(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupService(session_factory=sessions)

        with _mock_celery_delay():
            result = service.create_backup(workspace_id=workspace_id)
        assert result["backup_type"] == "full"

    def test_create_backup_celery_unavailable(self, sessions):
        """Ensure create_backup works when Celery task.delay is unavailable."""
        workspace_id = _seed_workspace(sessions)
        service = BackupService(session_factory=sessions)

        with patch("app.workers.backup_tasks.run_backup_task.delay", side_effect=ImportError("no celery broker")):
            result = service.create_backup(workspace_id=workspace_id, backup_type="full")
        assert result["status"] == "pending"

    def test_encrypt_decrypt_artifact(self, sessions):
        workspace_id = _seed_workspace(sessions)
        service = BackupService(session_factory=sessions)

        plaintext = "backup artifact data"
        encrypted = service.encrypt_artifact(plaintext)
        assert encrypted != plaintext

        decrypted = service.decrypt_artifact(encrypted)
        assert decrypted == plaintext

    def test_get_storage_adapter(self, sessions):
        service = BackupService(session_factory=sessions)
        adapter = service.get_storage_adapter()
        assert adapter is not None
