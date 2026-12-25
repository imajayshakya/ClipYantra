"""Integration tests for PUB-002 approve, cancel, retry API endpoints."""

from contextlib import contextmanager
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


def _create_post(client):
    response = client.post(
        "/api/v1/publishing/schedule",
        json={
            "social_account_id": SOCIAL_ACCOUNT_ID,
            "category": "reels",
            "due_at": "2026-12-31T12:00:00+00:00",
            "metadata": {},
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_approve_post():
    app = make_app()
    client = TestClient(app)

    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    post_id = _create_post(client)

    # Move to awaiting_approval via direct DB update since schedule creates draft
    from app.db.models import ScheduledPost
    with sessions.begin() as db:
        post = db.get(ScheduledPost, post_id)
        post.state = "awaiting_approval"

    response = client.post(f"/api/v1/publishing/scheduled/{post_id}/approve", json={})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["state"] == "scheduled"


def test_cancel_post():
    app = make_app()
    client = TestClient(app)

    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    post_id = _create_post(client)

    response = client.post(f"/api/v1/publishing/scheduled/{post_id}/cancel", json={})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["state"] == "cancelled"


def test_retry_failed_post():
    app = make_app()
    client = TestClient(app)

    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    post_id = _create_post(client)

    # Move to failed state via direct DB update
    from app.db.models import ScheduledPost
    with sessions.begin() as db:
        post = db.get(ScheduledPost, post_id)
        post.state = "failed"

    response = client.post(f"/api/v1/publishing/scheduled/{post_id}/retry", json={})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["state"] == "retry_wait"


def test_retry_unknown_outcome_requires_reconciliation():
    app = make_app()
    client = TestClient(app)

    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    post_id = _create_post(client)

    # Move to unknown_outcome state via direct DB update
    from app.db.models import ScheduledPost
    with sessions.begin() as db:
        post = db.get(ScheduledPost, post_id)
        post.state = "unknown_outcome"

    response = client.post(f"/api/v1/publishing/scheduled/{post_id}/retry", json={})
    assert response.status_code == 400, response.text
