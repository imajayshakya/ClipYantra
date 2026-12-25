"""BKP-001 integration tests: backup restore API."""

from unittest.mock import MagicMock, patch
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.api.v1.api import api_router
from app.db.base import Base
from app.db.models import Backup, Workspace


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

    return app


class TestBackupRestoreAPI:
    @patch("app.workers.backup_tasks.run_restore_verification.delay", return_value=MagicMock(id="task-1"))
    def test_restore_success(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        backup_id = UUID("550e8400-e29b-41d4-a716-446655440001")
        sync_factory = app.dependency_overrides[get_db_session]()
        with sync_factory.begin() as db:
            db.add(
                Backup(
                    id=str(backup_id),
                    workspace_id="one",
                    backup_type="full",
                    status="success",
                    file_path="backups/one/backup-123",
                    checksum="abc123",
                )
            )

        response = client.post(
            f"/api/v1/backups/{backup_id}/restore",
            json={
                "backup_id": str(backup_id),
                "restore_media": True,
                "restore_config": True,
            },
        )
        assert response.status_code == 202, response.text
        data = response.json()
        assert data["backup_id"] == str(backup_id)
        assert data["status"] == "pending"
        assert "restore_id" in data

    @patch("app.workers.backup_tasks.run_restore_verification.delay", return_value=MagicMock(id="task-1"))
    def test_restore_backup_not_found(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        response = client.post(
            "/api/v1/backups/00000000-0000-0000-0000-000000000000/restore",
            json={"backup_id": "00000000-0000-0000-0000-000000000000"},
        )
        assert response.status_code == 404, response.text

    @patch("app.workers.backup_tasks.run_restore_verification.delay", return_value=MagicMock(id="task-1"))
    def test_restore_not_restorable(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        backup_id = UUID("550e8400-e29b-41d4-a716-446655440002")
        sync_factory = app.dependency_overrides[get_db_session]()
        with sync_factory.begin() as db:
            db.add(
                Backup(
                    id=str(backup_id),
                    workspace_id="one",
                    backup_type="full",
                    status="failed",
                )
            )

        response = client.post(
            f"/api/v1/backups/{backup_id}/restore",
            json={"backup_id": str(backup_id)},
        )
        assert response.status_code == 400, response.text
        data = response.json()
        assert "not in a restorable state" in data.get("detail", "")

    @patch("app.workers.backup_tasks.run_restore_verification.delay", return_value=MagicMock(id="task-1"))
    def test_restore_workspace_isolation(self, mock_delay):
        app_one = make_app("one")
        client_one = TestClient(app_one)
        app_two = make_app("two")
        client_two = TestClient(app_two)

        backup_id = UUID("550e8400-e29b-41d4-a716-446655440003")
        sync_factory = app_one.dependency_overrides[get_db_session]()
        with sync_factory.begin() as db:
            db.add(
                Backup(
                    id=str(backup_id),
                    workspace_id="one",
                    backup_type="full",
                    status="success",
                )
            )

        response = client_two.post(
            f"/api/v1/backups/{backup_id}/restore",
            json={"backup_id": str(backup_id)},
        )
        # Workspace-scoped lookup means backup from workspace "one" is not
        # visible from workspace "two"'s database (separate in-memory DBs).
        assert response.status_code == 404, response.text
        data = response.json()
        assert "not found" in data.get("detail", "")

    @patch("app.workers.backup_tasks.run_restore_verification.delay", return_value=MagicMock(id="task-1"))
    def test_restore_body_path_mismatch(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        backup_id = UUID("550e8400-e29b-41d4-a716-446655440004")
        sync_factory = app.dependency_overrides[get_db_session]()
        with sync_factory.begin() as db:
            db.add(
                Backup(
                    id=str(backup_id),
                    workspace_id="one",
                    backup_type="full",
                    status="success",
                )
            )

        other_id = UUID("550e8400-e29b-41d4-a716-446655440005")
        response = client.post(
            f"/api/v1/backups/{backup_id}/restore",
            json={"backup_id": str(other_id)},
        )
        assert response.status_code == 400, response.text
        data = response.json()
        assert "does not match" in data.get("detail", "")
