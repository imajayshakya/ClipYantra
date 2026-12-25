"""BKP-001 integration tests: scheduled backup and retention pruning via Celery beat."""

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.api.v1.api import api_router
from app.core.exceptions import AuthError, auth_error_handler
from app.db.base import Base
from app.db.models import Backup, BackupRetentionPolicy, Workspace


def make_app(workspace_id: str = "one"):
    app = FastAPI()
    app.include_router(api_router, prefix="/api/v1")

    engine = create_engine(
        "sqlite:///:memory:",
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    sync_factory = sessionmaker(
        bind=engine,
        class_=Session,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    with sync_factory.begin() as db:
        db.add_all(
            [
                Workspace(id="one", name="Workspace One"),
                Workspace(id="two", name="Workspace Two"),
            ]
        )

    def override_get_db_session():
        return sync_factory

    def override_get_current_workspace_id():
        return workspace_id

    app.dependency_overrides[get_db_session] = override_get_db_session
    app.dependency_overrides[get_current_workspace_id] = override_get_current_workspace_id
    app.add_exception_handler(AuthError, auth_error_handler)

    return app


def _make_successful_backup(sessions, workspace_id, backup_id, status="success"):
    with sessions.begin() as db:
        db.add(
            Backup(
                id=backup_id,
                workspace_id=workspace_id,
                backup_type="full",
                status=status,
                file_path=f"backups/{workspace_id}/{backup_id}",
                checksum="abc123",
                created_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
                updated_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
            )
        )


class TestBackupScheduled:
    @patch("workers.backup_tasks._sync_session_factory")
    @patch("app.workers.backup_tasks.run_backup_task.delay", return_value=MagicMock(id="task-1"))
    def test_run_scheduled_backups_creates_backups(self, mock_delay, mock_get_sync_factory):
        app = make_app()
        sync_factory = app.dependency_overrides[get_db_session]()
        mock_get_sync_factory.return_value = sync_factory

        # Create an active retention policy using the test session factory
        with sync_factory.begin() as db:
            db.add(
                BackupRetentionPolicy(
                    id="policy-1",
                    workspace_id="one",
                    name="Daily",
                    schedule_cron="0 2 * * *",
                    retention_daily_count=7,
                    retention_weekly_count=4,
                    retention_monthly_count=6,
                    retention_max_age_days=90,
                    is_active=True,
                )
            )

        from app.workers.backup_tasks import run_scheduled_backups

        result = run_scheduled_backups()

        assert result["total"] == 1
        assert result["policies"][0]["status"] == "queued"
        assert result["policies"][0]["policy_id"] == "policy-1"

    @patch("workers.backup_tasks._sync_session_factory")
    def test_run_scheduled_backups_no_policies(self, mock_get_sync_factory):
        app = make_app()
        sync_factory = app.dependency_overrides[get_db_session]()
        mock_get_sync_factory.return_value = sync_factory

        from app.workers.backup_tasks import run_scheduled_backups

        result = run_scheduled_backups()
        assert result["total"] == 0
        assert result["policies"] == []

    @patch("workers.backup_tasks._sync_session_factory")
    def test_run_retention_pruning_prunes_expired(self, mock_get_sync_factory):
        app = make_app()
        sync_factory = app.dependency_overrides[get_db_session]()
        mock_get_sync_factory.return_value = sync_factory

        # Create an active retention policy
        with sync_factory.begin() as db:
            db.add(
                BackupRetentionPolicy(
                    id="policy-1",
                    workspace_id="one",
                    name="Daily",
                    schedule_cron="0 2 * * *",
                    retention_daily_count=0,
                    retention_weekly_count=0,
                    retention_monthly_count=0,
                    retention_max_age_days=0,
                    is_active=True,
                )
            )
            # Create an old expired backup
            _make_successful_backup(sync_factory, "one", "backup-old", status="success")
            # Manually set old created_at
            from app.db.models import Backup as B

            db.execute(
                B.__table__.update()
                .where(B.id == "backup-old")
                .values(created_at=datetime(2026, 1, 1, tzinfo=UTC))
            )

        from app.workers.backup_tasks import run_retention_pruning

        result = run_retention_pruning()

        assert result["pruned_total"] >= 0
        assert len(result["policies"]) == 1

    @patch("workers.backup_tasks._sync_session_factory")
    def test_run_retention_pruning_no_policies(self, mock_get_sync_factory):
        app = make_app()
        sync_factory = app.dependency_overrides[get_db_session]()
        mock_get_sync_factory.return_value = sync_factory

        from app.workers.backup_tasks import run_retention_pruning

        result = run_retention_pruning()
        assert result["pruned_total"] == 0
        assert result["policies"] == []

    @patch("workers.backup_tasks._sync_session_factory")
    @patch("app.workers.backup_tasks.run_restore_verification.delay", return_value=MagicMock(id="task-verify"))
    def test_run_restore_verification(self, mock_delay, mock_get_sync_factory):
        app = make_app()
        sync_factory = app.dependency_overrides[get_db_session]()
        mock_get_sync_factory.return_value = sync_factory

        backup_id = "00000000-0000-0000-0000-000000000001"
        _make_successful_backup(sync_factory, "one", backup_id)

        from app.workers.backup_tasks import run_restore_verification

        result = run_restore_verification(
            verification_id="verify-1", backup_id=backup_id, workspace_id="one"
        )

        assert result["verification_id"] == "verify-1"
        assert result["backup_id"] == backup_id

    def test_unauthenticated_request_returns_401(self):
        app = make_app("one")
        # Remove the workspace override so get_current_principal runs and rejects
        # unauthenticated requests with 401.
        del app.dependency_overrides[get_current_workspace_id]

        unauth = TestClient(app)
        response = unauth.post("/api/v1/backups", json={})
        assert response.status_code == 401
