"""Integration tests for AN-001 analytics snapshots API endpoints."""

from datetime import UTC, datetime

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


def test_create_and_list_snapshots():
    app = make_app()
    client = TestClient(app)

    # Create a snapshot
    response = client.post(
        "/api/v1/analytics/snapshots",
        json={
            "post_id": "00000000-0000-0000-0000-000000000002",
            "platform": "youtube",
            "metric_type": "views",
            "metric_value": 1234.5,
            "recorded_at": "2026-12-01T12:00:00+00:00",
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["platform"] == "youtube"
    assert data["metric_value"] == 1234.5
    assert data["id"] is not None

    # List snapshots
    response = client.get("/api/v1/analytics/snapshots")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["metric_type"] == "views"


def test_get_snapshot_by_id():
    app = make_app()
    client = TestClient(app)

    create_resp = client.post(
        "/api/v1/analytics/snapshots",
        json={
            "platform": "instagram",
            "metric_type": "likes",
            "metric_value": 50.0,
            "recorded_at": "2026-12-02T12:00:00+00:00",
        },
    )
    snapshot_id = create_resp.json()["id"]

    response = client.get(f"/api/v1/analytics/snapshots/{snapshot_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == snapshot_id
    assert data["platform"] == "instagram"


def test_get_snapshot_not_found():
    app = make_app()
    client = TestClient(app)

    response = client.get(
        "/api/v1/analytics/snapshots/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404


def test_create_snapshot_validation():
    app = make_app()
    client = TestClient(app)

    # Negative metric value rejected (Pydantic validation -> 422)
    response = client.post(
        "/api/v1/analytics/snapshots",
        json={
            "platform": "youtube",
            "metric_type": "views",
            "metric_value": -1.0,
            "recorded_at": "2026-12-01T12:00:00+00:00",
        },
    )
    assert response.status_code == 422, response.text

    # Invalid platform rejected (Pydantic validation -> 422)
    response = client.post(
        "/api/v1/analytics/snapshots",
        json={
            "platform": "unknown-platform",
            "metric_type": "views",
            "metric_value": 10.0,
            "recorded_at": "2026-12-01T12:00:00+00:00",
        },
    )
    assert response.status_code == 422, response.text


def test_list_snapshots_filters():
    app = make_app()
    client = TestClient(app)

    client.post(
        "/api/v1/analytics/snapshots",
        json={
            "platform": "youtube",
            "metric_type": "views",
            "metric_value": 100.0,
            "recorded_at": "2026-12-01T12:00:00+00:00",
        },
    )
    client.post(
        "/api/v1/analytics/snapshots",
        json={
            "platform": "instagram",
            "metric_type": "views",
            "metric_value": 200.0,
            "recorded_at": "2026-12-02T12:00:00+00:00",
        },
    )

    response = client.get(
        "/api/v1/analytics/snapshots?platform=youtube&metric_type=views"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["platform"] == "youtube"
