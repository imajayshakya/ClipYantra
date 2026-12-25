"""BKP-001 integration tests: backup list, trigger, detail, status API."""

"""BKP-001 integration tests: backup list, trigger, detail, status API."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.api.v1.api import api_router
from app.db.base import Base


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
        from app.db.models import Workspace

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


class TestBackupsAPI:
    @patch("app.workers.backup_tasks.run_backup_task.delay", return_value=MagicMock(id="task-1"))
    def test_create_backup(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        response = client.post(
            "/api/v1/backups",
            json={"backup_type": "full"},
        )
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["backup_type"] == "full"
        assert data["status"] == "pending"
        assert data["workspace_id"] == "one"
        assert "id" in data

    @patch("app.workers.backup_tasks.run_backup_task.delay", return_value=MagicMock(id="task-1"))
    def test_create_backup_db_only(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        response = client.post(
            "/api/v1/backups",
            json={"backup_type": "db_only"},
        )
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["backup_type"] == "db_only"
        assert data["status"] == "pending"

    @patch("app.workers.backup_tasks.run_backup_task.delay", return_value=MagicMock(id="task-1"))
    def test_create_backup_default_full(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        response = client.post("/api/v1/backups", json={})
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["backup_type"] == "full"
        assert data["status"] == "pending"

    @patch("app.workers.backup_tasks.run_backup_task.delay", return_value=MagicMock(id="task-1"))
    def test_list_backups(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        client.post("/api/v1/backups", json={"backup_type": "full"})
        client.post("/api/v1/backups", json={"backup_type": "db_only"})

        response = client.get("/api/v1/backups")
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2
        assert data["skip"] == 0
        assert data["limit"] == 20

    @patch("app.workers.backup_tasks.run_backup_task.delay", return_value=MagicMock(id="task-1"))
    def test_list_backups_pagination(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        client.post("/api/v1/backups", json={"backup_type": "full"})
        client.post("/api/v1/backups", json={"backup_type": "full"})
        client.post("/api/v1/backups", json={"backup_type": "full"})

        response = client.get("/api/v1/backups?skip=1&limit=1")
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["total"] == 3
        assert len(data["items"]) == 1
        assert data["skip"] == 1
        assert data["limit"] == 1

    @patch("app.workers.backup_tasks.run_backup_task.delay", return_value=MagicMock(id="task-1"))
    def test_list_backups_filter_by_type(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        client.post("/api/v1/backups", json={"backup_type": "full"})
        client.post("/api/v1/backups", json={"backup_type": "db_only"})
        client.post("/api/v1/backups", json={"backup_type": "media_only"})

        response = client.get("/api/v1/backups?backup_type=full")
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["backup_type"] == "full"

    @patch("app.workers.backup_tasks.run_backup_task.delay", return_value=MagicMock(id="task-1"))
    def test_list_backups_filter_by_status(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        client.post("/api/v1/backups", json={"backup_type": "full"})
        client.post("/api/v1/backups", json={"backup_type": "full"})

        response = client.get("/api/v1/backups?status=pending")
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["total"] == 2
        for item in data["items"]:
            assert item["status"] == "pending"

    @patch("app.workers.backup_tasks.run_backup_task.delay", return_value=MagicMock(id="task-1"))
    def test_list_backups_workspace_scoped(self, mock_delay):
        app_one = make_app("one")
        client_one = TestClient(app_one)
        app_two = make_app("two")
        client_two = TestClient(app_two)

        client_one.post("/api/v1/backups", json={"backup_type": "full"})
        client_two.post("/api/v1/backups", json={"backup_type": "full"})

        data_one = client_one.get("/api/v1/backups").json()
        data_two = client_two.get("/api/v1/backups").json()

        assert data_one["total"] == 1
        assert data_two["total"] == 1

    @patch("app.workers.backup_tasks.run_backup_task.delay", return_value=MagicMock(id="task-1"))
    def test_get_backup_detail(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        create_resp = client.post(
            "/api/v1/backups", json={"backup_type": "full"}
        )
        backup_id = create_resp.json()["id"]

        response = client.get(f"/api/v1/backups/{backup_id}")
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["id"] == backup_id
        assert data["workspace_id"] == "one"
        assert data["backup_type"] == "full"
        assert data["status"] == "pending"

    def test_get_backup_not_found(self):
        app = make_app("one")
        client = TestClient(app)

        response = client.get("/api/v1/backups/00000000-0000-0000-0000-000000000000")
        assert response.status_code == 404, response.text

    @patch("app.workers.backup_tasks.run_backup_task.delay", return_value=MagicMock(id="task-1"))
    def test_backup_status_summary(self, mock_delay):
        app = make_app("one")
        client = TestClient(app)

        client.post("/api/v1/backups", json={"backup_type": "full"})
        client.post("/api/v1/backups", json={"backup_type": "full"})

        response = client.get("/api/v1/backups/status")
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["total"] == 2
        assert data["pending"] == 2
        assert data["success"] == 0
        assert data["failed"] == 0
        assert data["running"] == 0

    def test_backup_status_empty(self):
        app = make_app("one")
        client = TestClient(app)

        response = client.get("/api/v1/backups/status")
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["total"] == 0
        assert data["success"] == 0
        assert data["failed"] == 0
        assert data["pending"] == 0
        assert data["running"] == 0
        assert data["latest_success_at"] is None
