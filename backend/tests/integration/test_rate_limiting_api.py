"""SEC-001 integration tests: rate limiting API (429 responses with Retry-After)."""

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.dependencies import get_db_session
from app.db.base import Base
from app.db.models import Workspace
from app.main import create_app
from app.middleware.rate_limiting import RateLimitingMiddleware
from tests.integration.auth_fixtures import create_authenticated_client


@pytest.fixture
def rate_limit_sessions():
    """In-memory SQLite session factory for rate limiting integration tests."""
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


def _make_headers(client):
    return {"Authorization": client.headers["Authorization"]}


def _make_rate_limited_app(sessions, workspace_id: str):
    """Create app with tiny rate limit capacity so 429 triggers deterministically."""
    app = create_app()
    app.dependency_overrides[get_db_session] = lambda: sessions

    @app.get("/api/v1/test-echo")
    async def test_echo(request: Request):
        return JSONResponse(content={"ok": True})

    # Remove existing RateLimitingMiddleware and re-add with low limits
    new_middleware = []
    for m in app.user_middleware:
        if m.cls is not RateLimitingMiddleware:
            new_middleware.append(m)
    app.user_middleware = new_middleware
    app.add_middleware(
        RateLimitingMiddleware,
        workspace_capacity=2,
        workspace_refill_rate=0.1,
        ip_capacity=2,
        ip_refill_rate=0.1,
    )
    app.build_middleware_stack()

    client = create_authenticated_client(app, sessions, workspace_id=workspace_id)
    return app, client


class TestRateLimitingAPI:
    def test_rate_limit_exceeded_returns_429(self, rate_limit_sessions):
        app, client = _make_rate_limited_app(rate_limit_sessions, "one")

        headers = _make_headers(client)

        # Make requests until 429 (capacity=2, refill=0.1/s so 3rd request triggers)
        statuses = []
        for _ in range(10):
            response = client.get("/api/v1/test-echo", headers=headers)
            statuses.append(response.status_code)
            if 429 in statuses:
                break

        assert 429 in statuses, f"No 429 received; statuses: {statuses}"

        # Check Retry-After header on a 429 response
        response = client.get("/api/v1/test-echo", headers=headers)
        assert response.status_code == 429
        assert "Retry-After" in response.headers

    def test_normal_requests_return_200(self, rate_limit_sessions):
        app, client = _make_rate_limited_app(rate_limit_sessions, "one")

        headers = _make_headers(client)

        # Login POST already consumed 1 token; capacity=2 means one more GET succeeds
        response = client.get("/api/v1/test-echo", headers=headers)
        assert response.status_code == 200, response.text

        # Next GET exhausts capacity
        response = client.get("/api/v1/test-echo", headers=headers)
        assert response.status_code == 429

    def test_health_endpoint_exempt_from_rate_limit(self, rate_limit_sessions):
        sessions, app, client = self._make_app(rate_limit_sessions, "one")

        headers = _make_headers(client)

        # /health should never return 429 even after many requests
        for _ in range(50):
            response = client.get("/health", headers=headers)
            assert response.status_code != 429

    @staticmethod
    def _make_app(sessions, workspace_id: str):
        app = create_app()
        app.dependency_overrides[get_db_session] = lambda: sessions

        client = create_authenticated_client(app, sessions, workspace_id=workspace_id)
        return sessions, app, client
