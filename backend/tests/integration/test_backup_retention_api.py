"""BKP-001 integration tests: backup retention policy CRUD API."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.api.v1.api import api_router
from app.db.base import Base
from app.db.models import Workspace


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


class TestBackupRetentionPolicyAPI:
    def test_create_retention_policy(self):
        app = make_app("one")
        client = TestClient(app)

        response = client.post(
            "/api/v1/backup-retention-policies",
            json={
                "name": "Daily Retention",
                "schedule_cron": "0 2 * * *",
                "retention_daily_count": 7,
                "retention_weekly_count": 4,
                "retention_monthly_count": 6,
                "retention_max_age_days": 90,
                "is_active": True,
            },
        )
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["name"] == "Daily Retention"
        assert data["schedule_cron"] == "0 2 * * *"
        assert data["retention_daily_count"] == 7
        assert data["workspace_id"] == "one"
        assert "id" in data

    def test_list_retention_policies(self):
        app = make_app("one")
        client = TestClient(app)

        client.post(
            "/api/v1/backup-retention-policies",
            json={
                "name": "Policy 1",
                "schedule_cron": "0 2 * * *",
            },
        )
        client.post(
            "/api/v1/backup-retention-policies",
            json={
                "name": "Policy 2",
                "schedule_cron": "0 3 * * *",
            },
        )

        response = client.get("/api/v1/backup-retention-policies")
        assert response.status_code == 200, response.text
        data = response.json()
        assert len(data) == 2

    def test_get_retention_policy(self):
        app = make_app("one")
        client = TestClient(app)

        create_resp = client.post(
            "/api/v1/backup-retention-policies",
            json={
                "name": "Policy",
                "schedule_cron": "0 2 * * *",
            },
        )
        policy_id = create_resp.json()["id"]

        response = client.get(f"/api/v1/backup-retention-policies/{policy_id}")
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["id"] == policy_id
        assert data["name"] == "Policy"

    def test_update_retention_policy(self):
        app = make_app("one")
        client = TestClient(app)

        create_resp = client.post(
            "/api/v1/backup-retention-policies",
            json={
                "name": "Policy",
                "schedule_cron": "0 2 * * *",
            },
        )
        policy_id = create_resp.json()["id"]

        response = client.put(
            f"/api/v1/backup-retention-policies/{policy_id}",
            json={
                "name": "Updated Policy",
                "retention_daily_count": 14,
            },
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["name"] == "Updated Policy"
        assert data["retention_daily_count"] == 14

    def test_delete_retention_policy(self):
        app = make_app("one")
        client = TestClient(app)

        create_resp = client.post(
            "/api/v1/backup-retention-policies",
            json={
                "name": "Policy",
                "schedule_cron": "0 2 * * *",
            },
        )
        policy_id = create_resp.json()["id"]

        response = client.delete(f"/api/v1/backup-retention-policies/{policy_id}")
        assert response.status_code == 204, response.text

        # Verify deleted
        response = client.get(f"/api/v1/backup-retention-policies/{policy_id}")
        assert response.status_code == 404, response.text

    def test_retention_policy_workspace_scoped(self):
        app_one = make_app("one")
        client_one = TestClient(app_one)
        app_two = make_app("two")
        client_two = TestClient(app_two)

        client_one.post(
            "/api/v1/backup-retention-policies",
            json={"name": "Policy One", "schedule_cron": "0 2 * * *"},
        )
        client_two.post(
            "/api/v1/backup-retention-policies",
            json={"name": "Policy Two", "schedule_cron": "0 2 * * *"},
        )

        data_one = client_one.get("/api/v1/backup-retention-policies").json()
        data_two = client_two.get("/api/v1/backup-retention-policies").json()

        assert len(data_one) == 1
        assert len(data_two) == 1

    def test_apply_retention_policy(self):
        app = make_app("one")
        client = TestClient(app)

        create_resp = client.post(
            "/api/v1/backup-retention-policies",
            json={
                "name": "Policy",
                "schedule_cron": "0 2 * * *",
            },
        )
        policy_id = create_resp.json()["id"]

        response = client.post(
            f"/api/v1/backup-retention-policies/{policy_id}/apply"
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert "pruned_count" in data

    def test_get_retention_policy_not_found(self):
        app = make_app("one")
        client = TestClient(app)

        response = client.get(
            "/api/v1/backup-retention-policies/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404, response.text
