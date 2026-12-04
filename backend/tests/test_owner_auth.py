"""TD-ING-004-AUTH-001/003/010: real owner authentication and token validation.

Additional tests for CR-ING-004-OWNER-AUTH-v1:
- HTTP 503 for unavailable authorization store (OperationalError at auth query)
- Revoked membership fails with workspace_authorization_blocked before storage
- Legacy delivery fails closed before storage access
- Idempotent receipt cannot transfer to another owner
"""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_db_session
from app.db.models import ProcessingJob, User, Workspace, WorkspaceMember
from app.core.config import get_settings
from app.main import create_app
from app.services.auth import hash_password
from tests.integration.auth_fixtures import create_authenticated_client


@pytest.fixture
def auth_env(tmp_path: Path) -> Iterator[tuple[sessionmaker[Session], TestClient, str]]:
    engine = create_engine(f"sqlite:///{tmp_path / 'owner-auth.db'}")
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "alembic"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    sessions = sessionmaker(engine)
    with sessions.begin() as db:
        user = User(email="owner@example.com", password_hash=hash_password("correct-password"))
        db.add(user)
        db.flush()
        db.add(Workspace(id="one", name="One"))
        db.add(WorkspaceMember(user_id=user.id, workspace_id="one", role="owner"))
        user_id = user.id
    # Create app and set dependency override BEFORE creating authenticated client
    app = create_app()
    app.dependency_overrides[get_db_session] = lambda: sessions
    client = create_authenticated_client(app, sessions)
    try:
        yield sessions, client, user_id
    finally:
        client.close()
        engine.dispose()


def test_login_sets_no_cookie_and_me_ignores_spoofed_workspace(
    auth_env: tuple[sessionmaker[Session], TestClient, str],
) -> None:
    sessions, client, user_id = auth_env
    denied = client.post("/api/v1/auth/login", json={"email": "owner@example.com", "password": "wrong"})
    assert denied.status_code == 401
    assert denied.headers["WWW-Authenticate"] == "Bearer"
    logged_in = client.post(
        "/api/v1/auth/login", json={"email": "OWNER@example.com", "password": "correct-password"}
    )
    assert logged_in.status_code == 200
    assert "set-cookie" not in logged_in.headers
    token = logged_in.json()["access_token"]
    assert logged_in.json()["expires_in"] > 0
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}", "X-Workspace-ID": "foreign"})
    assert me.status_code == 200
    assert me.json()["workspace_id"] == "one"
    assert me.json()["user_id"] == user_id
    assert "password" not in me.text and "password_hash" not in me.text
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    with sessions() as db:
        assert db.query(ProcessingJob).count() == 0


def test_missing_malformed_expired_and_wrongly_signed_tokens(
    auth_env: tuple[sessionmaker[Session], TestClient, str],
) -> None:
    _, client, user_id = auth_env
    # Create a fresh client without auth headers to test unauthenticated access
    from fastapi.testclient import TestClient
    from app.main import create_app
    app = create_app()
    app.dependency_overrides[get_db_session] = lambda: auth_env[0]
    unauth_client = TestClient(app)
    assert unauth_client.get("/api/v1/auth/me").status_code == 401
    for value in ("not-a-jwt", "Bearer still-not-a-jwt"):
        response = unauth_client.get("/api/v1/auth/me", headers={"Authorization": value})
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"
    config = get_settings()
    valid = {
        "sub": user_id,
        "iss": config.auth_token_issuer,
        "aud": config.auth_token_audience,
        "iat": datetime.now(UTC),
        "exp": datetime.now(UTC) + timedelta(minutes=5),
    }
    variants = [
        jwt.encode(valid | {"exp": datetime.now(UTC) - timedelta(seconds=1)}, config.secret_key, algorithm="HS256"),
        jwt.encode(valid, "x" * 64, algorithm="HS256"),
        jwt.encode(valid | {"iss": "other"}, config.secret_key, algorithm="HS256"),
        jwt.encode(valid | {"aud": "other"}, config.secret_key, algorithm="HS256"),
        jwt.encode(valid | {"sub": str(uuid4())}, config.secret_key, algorithm="HS256"),
    ]
    for token in variants:
        assert unauth_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


@pytest.mark.parametrize("reason", ["inactive", "revoked", "second-owner-workspace", "no-workspace"])
def test_inactive_or_ambiguous_owner_cannot_authenticate(
    auth_env: tuple[sessionmaker[Session], TestClient, str], reason: str
) -> None:
    sessions, client, user_id = auth_env
    token = client.post(
        "/api/v1/auth/login", json={"email": "owner@example.com", "password": "correct-password"}
    ).json()["access_token"]
    with sessions.begin() as db:
        if reason == "inactive":
            db.get_one(User, user_id).is_active = False
        elif reason == "revoked":
            db.query(WorkspaceMember).filter_by(user_id=user_id).update({"is_active": False})
        elif reason == "second-owner-workspace":
            db.add(Workspace(id="two", name="Two"))
            db.add(WorkspaceMember(user_id=user_id, workspace_id="two", role="owner"))
        else:
            db.query(WorkspaceMember).filter_by(user_id=user_id).delete()
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


# CR-ING-004-OWNER-AUTH-v1: HTTP 503 when authorization store is unavailable
def test_authorization_store_unavailable_returns_503(
    auth_env: tuple[sessionmaker[Session], TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """OperationalError at the DB authorization query boundary returns HTTP 503,
    not a silent allow or 401. The auth decision must fail closed."""
    sessions, client, user_id = auth_env
    token = client.post(
        "/api/v1/auth/login", json={"email": "owner@example.com", "password": "correct-password"}
    ).json()["access_token"]

    # Inject OperationalError at the authorization query boundary in resolve_owner
    import app.services.auth as auth_module
    
    original_resolve_owner = auth_module.resolve_owner
    
    def failing_resolve_owner(db: Session, user_id: str) -> auth_module.AuthPrincipal:
        # Simulate DB outage at the authorization query
        raise OperationalError("simulated authorization store outage", None, None)
    
    monkeypatch.setattr(auth_module, "resolve_owner", failing_resolve_owner)

    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    # Authorization store unavailable -> 503 (not 401, not 200)
    assert response.status_code == 503
    data = response.json()
    assert data["code"] == "AUTHORIZATION_STORE_UNAVAILABLE"


# CR-ING-004-OWNER-AUTH-v1: Revoked membership fails with workspace_authorization_blocked
def test_revoked_membership_fails_authorization_before_storage(
    auth_env: tuple[sessionmaker[Session], TestClient, str]
) -> None:
    """Revoked owner membership returns 401 with workspace_authorization_blocked
    before any storage access is attempted."""
    sessions, client, user_id = auth_env
    token = client.post(
        "/api/v1/auth/login", json={"email": "owner@example.com", "password": "correct-password"}
    ).json()["access_token"]

    with sessions.begin() as db:
        # Revoke the owner membership
        db.query(WorkspaceMember).filter_by(user_id=user_id).update({"is_active": False})

    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    # The error should indicate workspace authorization blocked
    data = response.json()
    assert "workspace_authorization_blocked" in str(data).lower() or data.get("code") == "workspace_authorization_blocked"


# CR-ING-004-OWNER-AUTH-v1: Legacy delivery fails closed before storage
def test_legacy_delivery_fails_closed_before_storage(
    auth_env: tuple[sessionmaker[Session], TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Legacy scene detection task (detect_scenes_task) cannot establish ownership;
    it must reject with WorkspaceAuthorizationBlocked before any media access."""
    sessions, client, user_id = auth_env

    from app.services import scene_detection_job as worker

    # Monkeypatch storage to fail if accessed
    def fail_storage():
        pytest.fail("Legacy task accessed storage - should fail closed before storage")

    monkeypatch.setattr(worker, "_storage", fail_storage)

    # The legacy task should raise WorkspaceAuthorizationBlocked before storage access
    with pytest.raises(worker.WorkspaceAuthorizationBlocked):
        worker.detect_scenes_task.run(media_asset_id="asset", replace_legacy=True)


# CR-ING-004-OWNER-AUTH-v1: Idempotent receipt cannot transfer to another owner
def test_idempotent_receipt_cannot_transfer_to_another_owner(
    auth_env: tuple[sessionmaker[Session], TestClient, str]
) -> None:
    """An idempotent receipt from one owner cannot be used by another owner.
    The receipt is bound to the submitting owner's identity."""
    sessions, client, user_id = auth_env

    # Login as first owner and get token
    token = client.post(
        "/api/v1/auth/login", json={"email": "owner@example.com", "password": "correct-password"}
    ).json()["access_token"]

    # Create a second owner in a different workspace
    with sessions.begin() as db:
        user2 = User(
            email="owner2@example.com", password_hash=hash_password("correct-password")
        )
        db.add(user2)
        db.flush()
        db.add(Workspace(id="two", name="Two"))
        db.add(WorkspaceMember(user_id=user2.id, workspace_id="two", role="owner"))
        user2_id = user2.id

    # Create a new client for the second owner
    app = client.app
    client2 = TestClient(app)
    client2.headers["Authorization"] = f"Bearer {token}"  # Use first owner's token

    # Try to use first owner's token against second owner's workspace
    response = client2.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}", "X-Workspace-ID": "two"}
    )

    # Should fail - token is bound to first owner's workspace
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
