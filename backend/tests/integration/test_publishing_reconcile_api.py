"""Integration tests for PUB-002 reconcile API endpoints."""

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


def test_reconcile_get_returns_results():
    app = make_app()
    client = TestClient(app)

    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    # Create a scheduled post in unknown_outcome state via direct DB
    from app.db.models import ScheduledPost, PlatformPost
    with sessions.begin() as db:
        post = ScheduledPost(
            id="post-reconcile-1",
            workspace_id=WORKSPACE_ID,
            social_account_id=SOCIAL_ACCOUNT_ID,
            category="reels",
            metadata={},
            due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
            state="unknown_outcome",
        )
        db.add(post)
        platform_post = PlatformPost(
            id="platform-reconcile-1",
            scheduled_post_id="post-reconcile-1",
            external_post_id="ext-reconcile-1",
            permalink=None,
            published_at=None,
        )
        db.add(platform_post)

    # Mock the platform check to avoid real HTTP and invalid base64 token ref
    import app.services.reconciliation_service as rs

    def _mock_check(self, publisher, encrypted_token_ref, external_post_id):
        return True

    rs.ReconciliationService._check_platform_post = _mock_check

    response = client.get("/api/v1/publishing/reconcile")
    assert response.status_code == 200, response.text
    data = response.json()
    assert "reconciled_count" in data
    assert "results" in data


def test_reconcile_post_specific():
    app = make_app()
    client = TestClient(app)

    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    from app.db.models import ScheduledPost, PlatformPost
    with sessions.begin() as db:
        post = ScheduledPost(
            id="post-reconcile-2",
            workspace_id=WORKSPACE_ID,
            social_account_id=SOCIAL_ACCOUNT_ID,
            category="reels",
            metadata={},
            due_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
            state="unknown_outcome",
        )
        db.add(post)
        platform_post = PlatformPost(
            id="platform-reconcile-2",
            scheduled_post_id="post-reconcile-2",
            external_post_id="ext-reconcile-2",
            permalink=None,
            published_at=None,
        )
        db.add(platform_post)

    import app.services.reconciliation_service as rs

    def _mock_check(self, publisher, encrypted_token_ref, external_post_id):
        return True

    rs.ReconciliationService._check_platform_post = _mock_check

    response = client.post(
        "/api/v1/publishing/reconcile",
        json={"scheduled_post_id": "post-reconcile-2"},
    )
    assert response.status_code == 202, response.text
    data = response.json()
    assert "reconciled_count" in data
    assert "results" in data
