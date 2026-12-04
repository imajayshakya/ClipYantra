"""Test fixtures for ING-004 owner authentication (TD-ING-004-AUTH-001..010).

Synthetic-only fixtures. Do not commit real credentials. Fixture password is
'test-owner-password-123' and is intentionally weak for deterministic tests only.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.models import (
    MediaAsset,
    OutboxEvent,
    ProcessingJob,
    Scene,
    SourceRecord,
    SourceRights,
    User,
    WorkspaceMember,
)
from app.services.auth import hash_password, issue_access_token

# Fixture constants (synthetic only — never use in production)
FIXTURE_OWNER_EMAIL = "owner@example.test"
FIXTURE_OWNER_PASSWORD = "test-owner-password-123"
FIXTURE_WORKSPACE_ID = "one"
FIXTURE_USER_ID = "user-owner-one"


@dataclass(frozen=True)
class SeededAuth:
    """Pre-seeded authentication context for the owner workspace 'one'."""

    user_id: str
    workspace_id: str
    email: str
    password: str  # synthetic only
    access_token: str


def _seed_owner_user(db: Session) -> User:
    """Ensure the fixture owner user exists and is active."""
    user = db.get(User, FIXTURE_USER_ID)
    if user is None:
        user = User(
            id=FIXTURE_USER_ID,
            email=FIXTURE_OWNER_EMAIL,
            password_hash=hash_password(FIXTURE_OWNER_PASSWORD),
            is_active=True,
            created_at=datetime.now(UTC),
        )
        db.add(user)
    else:
        # Ensure active and password matches fixture
        user.is_active = True
        user.password_hash = hash_password(FIXTURE_OWNER_PASSWORD)
    return user


def _seed_owner_membership(db: Session, user: User) -> None:
    """Ensure the fixture owner has exactly one owner membership for workspace 'one'."""
    existing = db.scalars(
        select(WorkspaceMember).where(
            WorkspaceMember.user_id == user.id,
            WorkspaceMember.role == "owner",
        )
    ).all()
    if not existing:
        membership = WorkspaceMember(
            id=str(uuid4()),
            user_id=user.id,
            workspace_id=FIXTURE_WORKSPACE_ID,
            role="owner",
            created_at=datetime.now(UTC),
        )
        db.add(membership)
    elif len(existing) > 1:
        # Enforce exactly one owner workspace for this fixture user
        for m in existing[1:]:
            db.delete(m)


def _seed_workspace_source(db: Session) -> None:
    """Ensure the fixture source/media asset exists in workspace 'one'."""
    source = db.get(SourceRecord, "source")
    if source is None:
        source = SourceRecord(
            id="source",
            workspace_id=FIXTURE_WORKSPACE_ID,
            title="Synthetic",
            source_type="local_upload",
            status="completed",
        )
        db.add(source)
    db.add(SourceRights(source_id="source", rights_declaration="owned"))
    asset = db.get(MediaAsset, "asset")
    if asset is None:
        asset = MediaAsset(
            id="asset",
            source_id="source",
            workspace_id=FIXTURE_WORKSPACE_ID,
            storage_key="input.mp4",
            checksum="0" * 64,
            container="mp4",
            video_codec="h264",
            width=16,
            height=16,
            duration_ms=2000,
            asset_role="original",
        )
        db.add(asset)


def seed_auth_fixture(db: Session) -> SeededAuth:
    """Create the complete fixture authentication context."""
    user = _seed_owner_user(db)
    _seed_owner_membership(db, user)
    _seed_workspace_source(db)
    # Issue a token using test settings (dev-only secret/issuer/audience)
    settings = Settings(
        secret_key="test-secret-key-do-not-use-in-production",
        auth_token_issuer="clipyantra-test",
        auth_token_audience="clipyantra-test",
        access_token_expire_minutes=30,
        app_env="test",
    )
    token = issue_access_token(user, settings)
    return SeededAuth(
        user_id=user.id,
        workspace_id=FIXTURE_WORKSPACE_ID,
        email=FIXTURE_OWNER_EMAIL,
        password=FIXTURE_OWNER_PASSWORD,
        access_token=token,
    )


def issue_token(
    client: TestClient,
    email: str = FIXTURE_OWNER_EMAIL,
    password: str = FIXTURE_OWNER_PASSWORD,
) -> str:
    """Call the real login endpoint and return the access token.

    TD-ING-004-AUTH-001
    """
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    assert data["token_type"] == "bearer"
    assert "expires_in" in data
    return data["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    """Return Authorization header for bearer token."""
    return {"Authorization": f"Bearer {token}"}


def create_authenticated_client(app: Any, sessions: Any, *, workspace_id: str = "one") -> TestClient:
    """Real database owner and real login; workspace headers have no authority."""
    from app.db.models import Workspace

    email = f"owner-{workspace_id}-{uuid4().hex}@example.test"
    with sessions.begin() as db:
        if db.get(Workspace, workspace_id) is None:
            db.add(Workspace(id=workspace_id, name=f"Fixture {workspace_id}"))
        user = create_active_user(db, email, FIXTURE_OWNER_PASSWORD, workspace_id)
        user_id = user.id
    client = TestClient(app)
    token = issue_token(client, email, FIXTURE_OWNER_PASSWORD)
    client.headers["Authorization"] = f"Bearer {token}"
    client.workspace_id = workspace_id
    client.user_id = user_id
    return client


def foreign_client(client: TestClient, sessions: sessionmaker[Session]) -> TestClient:
    return create_authenticated_client(client.app, sessions, workspace_id="two")


def create_active_user(
    db: Session,
    email: str,
    password: str,
    workspace_id: str,
    *,
    is_owner: bool = True,
) -> User:
    """Create an active user with optional owner membership in a workspace."""
    user = User(
        id=str(uuid4()),
        email=email,
        password_hash=hash_password(password),
        is_active=True,
        created_at=datetime.now(UTC),
    )
    db.add(user)
    db.flush()
    if is_owner:
        membership = WorkspaceMember(
            id=str(uuid4()),
            user_id=user.id,
            workspace_id=workspace_id,
            role="owner",
            created_at=datetime.now(UTC),
        )
        db.add(membership)
    return user


def create_inactive_user(db: Session, email: str, password: str) -> User:
    """Create an inactive user (no memberships)."""
    user = User(
        id=str(uuid4()),
        email=email,
        password_hash=hash_password(password),
        is_active=False,
        created_at=datetime.now(UTC),
    )
    db.add(user)
    return user


def create_nonmember_user(db: Session, email: str, password: str) -> User:
    """Create an active user with NO workspace memberships."""
    user = User(
        id=str(uuid4()),
        email=email,
        password_hash=hash_password(password),
        is_active=True,
        created_at=datetime.now(UTC),
    )
    db.add(user)
    return user


def create_foreign_owner(
    db: Session,
    email: str,
    password: str,
    foreign_workspace_id: str,
) -> User:
    """Create an active owner user in a DIFFERENT workspace."""
    user = User(
        id=str(uuid4()),
        email=email,
        password_hash=hash_password(password),
        is_active=True,
        created_at=datetime.now(UTC),
    )
    db.add(user)
    db.flush()
    membership = WorkspaceMember(
        id=str(uuid4()),
        user_id=user.id,
        workspace_id=foreign_workspace_id,
        role="owner",
        created_at=datetime.now(UTC),
    )
    db.add(membership)
    return user


def make_token(
    subject: str,
    *,
    settings: Settings | None = None,
    expires_delta: timedelta | None = None,
    issuer: str | None = None,
    audience: str | None = None,
    secret: str | None = None,
) -> str:
    """Generate a JWT for testing with customizable claims (TD-ING-004-AUTH-002..004).

    Defaults use test settings. Override any claim to produce malformed/expired/
    wrong-issuer/audience tokens for negative tests.
    """
    if settings is None:
        settings = Settings(
            secret_key="test-secret-key-do-not-use-in-production",
            auth_token_issuer="clipyantra-test",
            auth_token_audience="clipyantra-test",
            access_token_expire_minutes=30,
            app_env="test",
        )
    now = datetime.now(UTC)
    exp = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    claims: dict[str, Any] = {
        "sub": subject,
        "iss": issuer or settings.auth_token_issuer,
        "aud": audience or settings.auth_token_audience,
        "iat": now,
        "exp": exp,
    }
    return jwt.encode(claims, secret or settings.secret_key, algorithm="HS256")


def make_expired_token(subject: str = FIXTURE_USER_ID) -> str:
    """Generate an expired token (TD-ING-004-AUTH-003)."""
    return make_token(subject, expires_delta=timedelta(seconds=-10))


def make_wrong_issuer_token(subject: str = FIXTURE_USER_ID) -> str:
    """Generate a token with wrong issuer (TD-ING-004-AUTH-003)."""
    return make_token(subject, issuer="wrong-issuer")


def make_wrong_audience_token(subject: str = FIXTURE_USER_ID) -> str:
    """Generate a token with wrong audience (TD-ING-004-AUTH-003)."""
    return make_token(subject, audience="wrong-audience")


def make_tampered_token(subject: str = FIXTURE_USER_ID) -> str:
    """Generate a token signed with a different secret (TD-ING-004-AUTH-003)."""
    return make_token(subject, secret="different-secret")


def make_token_without_subject() -> str:
    """Generate a token missing the required 'sub' claim (TD-ING-004-AUTH-003)."""
    settings = Settings(
        secret_key="test-secret-key-do-not-use-in-production",
        auth_token_issuer="clipyantra-test",
        auth_token_audience="clipyantra-test",
        access_token_expire_minutes=30,
        app_env="test",
    )
    now = datetime.now(UTC)
    claims = {
        "iss": settings.auth_token_issuer,
        "aud": settings.auth_token_audience,
        "iat": now,
        "exp": now + timedelta(minutes=30),
    }
    return jwt.encode(claims, settings.secret_key, algorithm="HS256")


def make_token_with_altered_subject(original_subject: str, new_subject: str) -> str:
    """Generate a token with a subject that doesn't match the authenticated user (TD-ING-004-AUTH-009)."""
    return make_token(new_subject)


def revoke_owner_membership(db: Session, user_id: str, workspace_id: str) -> None:
    """Remove owner membership for a user in a workspace (TD-ING-004-AUTH-007)."""
    db.execute(
        WorkspaceMember.__table__.delete().where(
            WorkspaceMember.user_id == user_id,
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.role == "owner",
        )
    )


def set_user_active(db: Session, user_id: str, active: bool) -> None:
    """Set user active/inactive status (TD-ING-004-AUTH-005)."""
    user = db.get(User, user_id)
    if user:
        user.is_active = active


def create_legacy_job_without_submitter(
    db: Session,
    workspace_id: str = FIXTURE_WORKSPACE_ID,
    media_asset_id: str = "asset",
) -> ProcessingJob:
    """Create a ProcessingJob lacking submitted_by_user_id (TD-ING-004-AUTH-008).

    Legacy deliveries that predate the ownership model.
    """
    from hashlib import sha256
    job = ProcessingJob(
        id=str(uuid4()),
        workspace_id=workspace_id,
        job_kind="scene_detection",
        identity_hash=sha256(b"legacy-no-submitter").hexdigest(),
        source_video_id="source",
        status="queued",
        attempt_count=0,
        created_at=datetime.now(UTC),
    )
    db.add(job)
    # Add outbox event for dispatch
    event = OutboxEvent(
        aggregate_type="processing_job",
        aggregate_id=job.id,
        event_type="job.dispatch",
        payload={
            "version": 1,
            "job_kind": "scene_detection",
            "media_asset_id": media_asset_id,
            "params": {
                "threshold": 0.3,
                "min_scene_duration_ms": 1000,
                "extract_keyframes": False,
                "keyframe_format": "jpeg",
                "keyframe_quality": 80,
            },
        },
        status="pending",
        next_attempt_at=datetime.now(UTC),
    )
    db.add(event)
    return job


def assert_no_secrets_in_response(response_text: str) -> None:
    """Assert that no tokens, passwords, or private paths appear in responses."""
    # Check for bearer tokens (JWTs are base64url with dots)
    import re
    jwt_pattern = r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"
    assert not re.search(jwt_pattern, response_text), "JWT token leaked in response"
    # Check for fixture password
    assert FIXTURE_OWNER_PASSWORD not in response_text, "Fixture password leaked in response"
    # Check for private storage paths
    assert "storage" not in response_text.lower() or "storage_key" not in response_text.lower()


def assert_error_envelope(response, status_code: int, code: str) -> None:
    """Assert top-level error envelope shape with given code."""
    assert response.status_code == status_code
    data = response.json()
    assert "code" in data
    assert data["code"] == code
    assert "message" in data
    # WWW-Authenticate header for 401
    if status_code == 401:
        assert "www-authenticate" in response.headers
        assert response.headers["www-authenticate"].lower().startswith("bearer")
