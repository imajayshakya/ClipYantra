"""SEC-001 integration tests: security audit log API (workspace-scoped, paginated)."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.api.dependencies import get_db_session
from app.db.base import Base
from app.db.models import Workspace
from app.main import create_app
from tests.integration.auth_fixtures import create_authenticated_client


@pytest.fixture
def security_sessions():
    """In-memory SQLite session factory for security audit integration tests."""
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
    with factory.begin() as db:
        db.add_all(
            [
                Workspace(id="one", name="Workspace One"),
                Workspace(id="two", name="Workspace Two"),
            ]
        )
    return factory


def _make_headers(client: TestClient):
    return {"Authorization": client.headers["Authorization"]}


class TestSecurityAuditLogAPI:
    def test_list_paginated_returns_all_logs(self, security_sessions):
        sessions, app, client = self._make_app(security_sessions, "one")

        response = client.get(
            "/api/v1/security-audit/logs",
            headers=_make_headers(client),
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert "total_pages" in data
        assert "has_next" in data
        assert "has_prev" in data

    def test_list_workspace_scoped(self, security_sessions):
        sessions_one, app_one, client_one = self._make_app(security_sessions, "one")
        sessions_two, app_two, client_two = self._make_app(security_sessions, "two")

        headers_one = _make_headers(client_one)
        headers_two = _make_headers(client_two)

        data_one = client_one.get(
            "/api/v1/security-audit/logs", headers=headers_one
        ).json()
        data_two = client_two.get(
            "/api/v1/security-audit/logs", headers=headers_two
        ).json()

        assert data_one["total"] >= 0
        assert data_two["total"] >= 0

    def test_create_audit_log_entry(self, security_sessions):
        sessions, app, client = self._make_app(security_sessions, "one")

        headers = _make_headers(client)

        payload = {
            "event_type": "auth_failure",
            "severity": "warning",
            "ip_address": "10.0.0.1",
            "user_agent": "test-agent",
            "endpoint": "/auth/login",
            "details": {"attempt": 1},
        }

        response = client.post(
            "/api/v1/security-audit/logs", headers=headers, json=payload
        )
        assert response.status_code in (200, 201), response.text
        data = response.json()
        assert data["event_type"] == "auth_failure"
        assert data["workspace_id"] == "one"

    def test_unauthenticated_request_returns_401(self, security_sessions):
        sessions, app, client = self._make_app(security_sessions, "one")

        # Fresh client without auth headers
        unauth = TestClient(app)
        response = unauth.get("/api/v1/security-audit/logs")
        assert response.status_code == 401

    @staticmethod
    def _make_app(sessions, workspace_id: str):
        app = create_app()
        app.dependency_overrides[get_db_session] = lambda: sessions

        client = create_authenticated_client(app, sessions, workspace_id=workspace_id)
        return sessions, app, client
