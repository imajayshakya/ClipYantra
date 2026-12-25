"""Integration tests for AN-001 analytics comparison API endpoint."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.api.v1.api import api_router
from app.db.base import Base

TEST_DATABASE_URL_SYNC = "sqlite:///:memory:"


def make_app():
    app = FastAPI()
    app.include_router(api_router, prefix="/api/v1")

    engine = create_engine(
        TEST_DATABASE_URL_SYNC,
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    sync_factory = sessionmaker(
        bind=engine, class_=Session, expire_on_commit=False, autoflush=False, autocommit=False
    )

    def override_get_db_session():
        return sync_factory

    def override_get_current_workspace_id():
        return "00000000-0000-0000-0000-000000000001"

    app.dependency_overrides[get_db_session] = override_get_db_session
    app.dependency_overrides[get_current_workspace_id] = override_get_current_workspace_id

    return app


def _create_snapshot(client, platform, metric_type, value, recorded_at):
    return client.post(
        "/api/v1/analytics/snapshots",
        json={
            "platform": platform,
            "metric_type": metric_type,
            "metric_value": value,
            "recorded_at": recorded_at,
        },
    )


def test_compare_performance_by_platform():
    app = make_app()
    client = TestClient(app)

    _create_snapshot(client, "youtube", "views", 100.0, "2026-12-01T12:00:00+00:00")
    _create_snapshot(client, "youtube", "views", 300.0, "2026-12-02T12:00:00+00:00")
    _create_snapshot(client, "instagram", "views", 200.0, "2026-12-03T12:00:00+00:00")

    response = client.get(
        "/api/v1/analytics/compare?metric_type=views&dimension=platform"
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["metric_type"] == "views"
    assert data["dimension"] == "platform"
    assert len(data["breakdown"]) == 2

    youtube = next(b for b in data["breakdown"] if b["dimension_value"] == "youtube")
    assert youtube["sample_count"] == 2
    assert youtube["avg_value"] == 200.0
    assert youtube["min_value"] == 100.0
    assert youtube["max_value"] == 300.0


def test_compare_performance_invalid_dimension():
    app = make_app()
    client = TestClient(app)

    response = client.get(
        "/api/v1/analytics/compare?metric_type=views&dimension=bogus"
    )
    assert response.status_code == 400, response.text


def test_compare_performance_invalid_metric_type():
    app = make_app()
    client = TestClient(app)

    response = client.get(
        "/api/v1/analytics/compare?metric_type=bogus&dimension=platform"
    )
    # Service-level validation (metric_type is str query param) -> 400
    assert response.status_code == 400, response.text


def test_compare_performance_invalid_time_range():
    app = make_app()
    client = TestClient(app)

    response = client.get(
        "/api/v1/analytics/compare"
        "?metric_type=views&dimension=platform"
        "&recorded_from=2026-12-05T12:00:00Z"
        "&recorded_to=2026-12-01T12:00:00Z"
    )
    # recorded_from > recorded_to -> service raises -> 400
    assert response.status_code == 400, response.text


def test_compare_performance_empty():
    app = make_app()
    client = TestClient(app)

    response = client.get(
        "/api/v1/analytics/compare?metric_type=views&dimension=platform"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["breakdown"] == []
