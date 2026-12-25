"""Integration tests for PUB-003 Auto-publish & cron trigger API (AC-PUB-003-003, -004, -005)."""

from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.api.v1.api import api_router
from app.db.base import Base

WORKSPACE_ID = "00000000-0000-0000-0000-000000000001"
SOCIAL_ACCOUNT_ID = "00000000-0000-0000-0000-000000000002"


def make_app():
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
    from app.db.models import OAuthCredential, SocialAccount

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


def test_auto_publish_no_policies_202():
    app = make_app()
    client = TestClient(app)
    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    response = client.post(
        "/api/v1/publishing/auto-publish",
        json={"clip_context": {"video_url": "https://example.com/clip.mp4"}},
    )
    assert response.status_code == 202, response.text
    data = response.json()
    assert data["evaluated_policies"] == 0


def test_create_policy_rule_201():
    app = make_app()
    client = TestClient(app)
    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    # Create a policy first
    client.post(
        "/api/v1/publishing/policies",
        json={
            "account_id": SOCIAL_ACCOUNT_ID,
            "category": "reels",
            "mode": "automatic",
            "auto_publish_enabled": True,
        },
    )

    # List policies to get the id
    list_resp = client.get("/api/v1/publishing/policies")
    policy_id = list_resp.json()["items"][0]["id"]

    # Create rule
    response = client.post(
        f"/api/v1/publishing/policies/{policy_id}/rules",
        json={
            "condition_type": "category",
            "condition_value": "reels",
            "action": "auto_publish",
            "priority": 10,
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["condition_type"] == "category"
    assert data["action"] == "auto_publish"


def test_list_policy_rules():
    app = make_app()
    client = TestClient(app)
    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    client.post(
        "/api/v1/publishing/policies",
        json={
            "account_id": SOCIAL_ACCOUNT_ID,
            "category": "reels",
            "mode": "automatic",
            "auto_publish_enabled": True,
        },
    )
    list_resp = client.get("/api/v1/publishing/policies")
    policy_id = list_resp.json()["items"][0]["id"]

    client.post(
        f"/api/v1/publishing/policies/{policy_id}/rules",
        json={
            "condition_type": "category",
            "condition_value": "reels",
            "action": "auto_publish",
            "priority": 10,
        },
    )

    response = client.get(f"/api/v1/publishing/policies/{policy_id}/rules")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["total"] == 1


def test_trigger_cron_scheduler_202():
    app = make_app()
    client = TestClient(app)
    sessions = app.dependency_overrides[get_db_session]()
    _seed_social_account(sessions)

    response = client.post("/api/v1/publishing/cron/trigger")
    assert response.status_code == 202, response.text
    data = response.json()
    assert "triggered" in data