"""Integration tests for AN-001 analytics recommendations API endpoints."""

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


def test_generate_recommendations():
    app = make_app()
    client = TestClient(app)

    # Seed snapshots for platform dimension
    for i in range(5):
        _create_snapshot(
            client,
            "youtube",
            "views",
            100.0 + i * 100,
            "2026-12-01T12:00:00+00:00",
        )

    response = client.post(
        "/api/v1/analytics/recommendations/generate",
        json={"category": "platform", "metric_type": "views"},
    )
    assert response.status_code == 202, response.text
    data = response.json()
    assert data["generated_count"] == 1
    assert data["category"] == "platform"
    assert data["metric_type"] == "views"
    # Disclaimer present: probabilistic, not guaranteed
    assert "not guaranteed" in data["signal_disclaimer"]


def test_generate_recommendations_invalid_category():
    app = make_app()
    client = TestClient(app)

    response = client.post(
        "/api/v1/analytics/recommendations/generate",
        json={"category": "bogus", "metric_type": "views"},
    )
    # Pydantic validation rejects bogus category -> 422
    assert response.status_code == 422, response.text


def test_list_recommendations():
    app = make_app()
    client = TestClient(app)

    # Generate first so there are recommendations
    for i in range(3):
        _create_snapshot(
            client,
            "youtube",
            "views",
            100.0 + i * 50,
            "2026-12-01T12:00:00+00:00",
        )
    client.post(
        "/api/v1/analytics/recommendations/generate",
        json={"category": "platform", "metric_type": "views"},
    )

    response = client.get("/api/v1/analytics/recommendations")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    item = data["items"][0]
    assert 0 <= item["confidence_score"] <= 1
    assert item["sample_count"] >= 1
    assert "id" in item
    assert "generated_at" in item


def test_list_recommendations_by_category():
    app = make_app()
    client = TestClient(app)

    for i in range(3):
        _create_snapshot(
            client,
            "youtube",
            "views",
            100.0 + i * 50,
            "2026-12-01T12:00:00+00:00",
        )
    client.post(
        "/api/v1/analytics/recommendations/generate",
        json={"category": "platform", "metric_type": "views"},
    )

    response = client.get("/api/v1/analytics/recommendations?category=platform")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert all(i["category"] == "platform" for i in data["items"])
