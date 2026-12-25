"""Integration tests for PUB-001 Publishing API endpoints."""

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


def test_list_accounts_empty():
    app = make_app()
    client = TestClient(app)
    response = client.get("/api/v1/publishing/accounts")
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


def test_create_policy():
    app = make_app()
    client = TestClient(app)
    response = client.post(
        "/api/v1/publishing/policies",
        json={
            "account_id": "00000000-0000-0000-0000-000000000002",
            "category": "reels",
            "mode": "automatic",
            "auto_publish_enabled": True,
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["mode"] == "automatic"
    assert data["category"] == "reels"
    assert data["auto_publish_enabled"] is True


def test_list_policies():
    app = make_app()
    client = TestClient(app)
    client.post(
        "/api/v1/publishing/policies",
        json={
            "account_id": "00000000-0000-0000-0000-000000000003",
            "category": "shorts",
            "mode": "manual",
        },
    )
    response = client.get("/api/v1/publishing/policies")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
