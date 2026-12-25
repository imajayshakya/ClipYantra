"""Integration tests for PUB-002 schedule API endpoints."""

from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.api.v1.api import api_router
from app.db.base import Base

TEST_DATABASE_URL_SYNC = "sqlite:///:memory:"
WORKSPACE_ID = "00000000-0000-0000-0000-000000000001"
SOCIAL_ACCOUNT_ID = "00000000-0000-0000-0000-000000000002"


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
        return WORKSPACE_ID

    app.dependency_overrides[get_db_session] = override_get_db_session
    app.dependency_overrides[get_current_workspace_id] = override_get_current_workspace_id

    return app


def _seed_social_account(sessions):
    from app.db.models import SocialAccount, OAuthCredential

    with sessions.begin() as db:
        account = SocialAccount(
            id=SOCIAL_ACCOUNT_ID,
            workspace_id=WORKSPACE_ID,
            platform="instagram",
            platform_account_id="123456789",
            username="testuser",
            scopes={},
            status="connected",
        )
        db.add(account)
        cred = OAuthCredential(
            id="cred-1",
            social_account_id=SOCIAL_ACCOUNT_ID,
            encrypted_token_ref="encrypted-ref-123",
            token_type="Bearer",
            expires_at=None,
            scopes={},
        )
        db.add(cred)


def test_schedule_post_creates_draft():
    app = make_app()
    client = TestClient(app)

    # Seed a social account in the same database
    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    response = client.post(
        "/api/v1/publishing/schedule",
        json={
            "social_account_id": SOCIAL_ACCOUNT_ID,
            "category": "reels",
            "due_at": "2026-12-31T12:00:00+00:00",
            "metadata": {"clip_version_id": "clip-1"},
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["state"] == "draft"
    assert data["category"] == "reels"
    assert data["workspace_id"] == WORKSPACE_ID
    assert data["social_account_id"] == SOCIAL_ACCOUNT_ID


def test_list_scheduled_posts():
    app = make_app()
    client = TestClient(app)

    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    # Create one post via API
    client.post(
        "/api/v1/publishing/schedule",
        json={
            "social_account_id": SOCIAL_ACCOUNT_ID,
            "category": "reels",
            "due_at": "2026-12-31T12:00:00+00:00",
            "metadata": {},
        },
    )

    response = client.get("/api/v1/publishing/scheduled")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1


def test_get_scheduled_post_detail():
    app = make_app()
    client = TestClient(app)

    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    create_resp = client.post(
        "/api/v1/publishing/schedule",
        json={
            "social_account_id": SOCIAL_ACCOUNT_ID,
            "category": "reels",
            "due_at": "2026-12-31T12:00:00+00:00",
            "metadata": {},
        },
    )
    post_id = create_resp.json()["id"]

    response = client.get(f"/api/v1/publishing/scheduled/{post_id}")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["id"] == post_id
    assert data["state"] == "draft"
