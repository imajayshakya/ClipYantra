"""Authenticated source routes using real Alembic schema and real owner login."""

import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.config import Config
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_current_principal, get_db_session
from app.api.schemas import RightsDeclaration
from app.core.config import Settings
from app.db.models import User, Workspace, WorkspaceMember
from app.db.source_repository import SourceRepository
from app.main import create_app
from app.services.auth import AuthPrincipal, hash_password


@pytest.fixture(params=["sqlite", "postgres"])
def auth_source_store(request: pytest.FixtureRequest, tmp_path: Path):
    """Alembic-migrated DB + real owner login for source routes."""
    pg = request.param == "postgres"
    url = (
        os.environ.get("CLIPYANTRA_TEST_POSTGRES_URL")
        if pg
        else f"sqlite:///{tmp_path / 'source-auth.db'}"
    )
    if not url:
        pytest.skip("dedicated CLIPYANTRA_TEST_POSTGRES_URL not supplied")
    schema = "src_" + uuid4().hex
    admin = create_engine(url)
    if pg:
        assert admin.dialect.name == "postgresql"
        with admin.begin() as c:
            c.exec_driver_sql(f"CREATE SCHEMA {schema}")
    engine = (
        create_engine(url, connect_args={"options": "-csearch_path=" + schema}) if pg else admin
    )
    try:
        root = Path(__file__).resolve().parents[1]
        cfg = Config(str(root / "alembic.ini"))
        cfg.set_main_option("script_location", str(root / "alembic"))
        with engine.begin() as c:
            cfg.attributes["connection"] = c
            command.upgrade(cfg, "head")
        factory = sessionmaker(engine)
        with factory.begin() as db:
            workspace_id = "one"
            db.add(Workspace(id=workspace_id, name="Test Workspace"))
            user = User(
                id="user-owner-one",
                email="owner@example.com",
                password_hash=hash_password("correct-password"),
            )
            db.add(user)
            db.flush()
            db.add(WorkspaceMember(user_id=user.id, workspace_id=workspace_id, role="owner"))
        repo = SourceRepository(factory)
        app = create_app(settings=Settings(app_env="test"), source_store=repo)
        # Override the database session factory to use the test factory
        app.dependency_overrides[get_db_session] = lambda: factory
        client = TestClient(app)
        # Real login
        login = client.post(
            "/api/v1/auth/login",
            json={"email": "owner@example.com", "password": "correct-password"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        client.headers["Authorization"] = f"Bearer {token}"
        yield repo, client, workspace_id
    finally:
        engine.dispose()
        if pg:
            with admin.begin() as c:
                c.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
            admin.dispose()


def valid_payload() -> dict:
    return {
        "title": "Episode 42",
        "filename": "episode-42.mp4",
        "content_type": "video/mp4",
        "size_bytes": 1048576,
        "checksum": "0" * 64,
        "rights_declaration": RightsDeclaration.OWNED.value,
        "rights_note": "Created by the workspace owner",
        "content_profile": "podcast_interview",
    }


def test_create_upload_session_returns_202(auth_source_store):
    repo, client, workspace_id = auth_source_store
    payload = valid_payload()
    response = client.post(
        "/api/v1/sources/uploads",
        json=payload,
        headers={"Idempotency-Key": "auth-upload-key-001"},
    )
    assert response.status_code == 202
    data = response.json()
    assert data["source_id"]
    assert data["upload_session_id"]
    assert data["status"] == "pending_upload"
    assert data["rights_declaration"] == "owned"


def test_duplicate_idempotency_request_returns_same_ids(auth_source_store):
    repo, client, workspace_id = auth_source_store
    headers = {"Idempotency-Key": "auth-upload-key-002"}
    payload = valid_payload()
    first = client.post("/api/v1/sources/uploads", json=payload, headers=headers)
    second = client.post("/api/v1/sources/uploads", json=payload, headers=headers)
    assert first.status_code == 202
    assert second.status_code == 202
    assert second.json()["source_id"] == first.json()["source_id"]
    assert second.json()["upload_session_id"] == first.json()["upload_session_id"]


def test_idempotency_conflict_returns_contract_error(auth_source_store):
    repo, client, workspace_id = auth_source_store
    headers = {"Idempotency-Key": "auth-upload-key-003"}
    payload = valid_payload()
    first = client.post("/api/v1/sources/uploads", json=payload, headers=headers)
    changed_payload = valid_payload()
    changed_payload["title"] = "Episode 43"
    second = client.post("/api/v1/sources/uploads", json=changed_payload, headers=headers)
    assert first.status_code == 202
    assert second.status_code == 409
    body = second.json()
    assert body["code"] == "IDEMPOTENCY_CONFLICT"
    assert "request_id" in body


def test_unknown_blocked_rights_return_422(auth_source_store):
    repo, client, workspace_id = auth_source_store
    payload = valid_payload()
    payload["rights_declaration"] = "unknown_blocked"
    response = client.post(
        "/api/v1/sources/uploads",
        json=payload,
        headers={"Idempotency-Key": "auth-upload-key-004"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "RIGHTS_DECLARATION_BLOCKED"
    assert "request_id" in body


def test_invalid_request_uses_error_contract(auth_source_store):
    repo, client, workspace_id = auth_source_store
    payload = valid_payload()
    payload.pop("title")
    response = client.post(
        "/api/v1/sources/uploads",
        json=payload,
        headers={"Idempotency-Key": "auth-upload-key-005"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_FAILED"
    assert "request_id" in body


def test_source_list_and_detail(auth_source_store):
    repo, client, workspace_id = auth_source_store
    payload = valid_payload()
    created = client.post(
        "/api/v1/sources/uploads",
        json=payload,
        headers={"Idempotency-Key": "auth-upload-key-006"},
    )
    source_id = created.json()["source_id"]

    listed = client.get("/api/v1/sources")
    detailed = client.get(f"/api/v1/sources/{source_id}")

    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["source_id"] == source_id
    assert detailed.status_code == 200
    assert detailed.json()["rights_declaration"] == "owned"
    assert "password" not in detailed.text


def test_unavailable_source_store_returns_503():
    from app.main import create_app
    from app.core.config import Settings

    app = create_app(settings=Settings(app_env="test"), source_store=None)
    app.dependency_overrides[get_current_principal] = lambda: AuthPrincipal(
        user_id="owner-one", workspace_id="one"
    )

    client = TestClient(app)
    payload = valid_payload()
    response = client.post(
        "/api/v1/sources/uploads",
        json=payload,
        headers={"Idempotency-Key": "http-upload-key-007"},
    )
    assert response.status_code == 503
    assert response.json()["code"] == "SOURCE_STORE_UNAVAILABLE"


def test_complete_upload_triggers_validation_job(auth_source_store):
    repo, client, workspace_id = auth_source_store
    payload = valid_payload()
    headers = {"Idempotency-Key": "auth-upload-key-complete-001"}

    create_resp = client.post("/api/v1/sources/uploads", json=payload, headers=headers)
    assert create_resp.status_code == 202
    upload_session_id = create_resp.json()["upload_session_id"]

    complete_resp = client.post(
        "/api/v1/sources/uploads/complete",
        json={
            "upload_session_id": upload_session_id,
            "checksum": "0" * 64,
        },
        headers={"Idempotency-Key": "auth-complete-001"},
    )

    assert complete_resp.status_code == 202
    data = complete_resp.json()
    assert data["source_id"] == create_resp.json()["source_id"]
    assert data["status"] == "validating"
    assert "validation_job_id" in data
    assert data["validation_job_id"]


def test_complete_upload_checksum_mismatch_returns_400(auth_source_store):
    repo, client, workspace_id = auth_source_store
    payload = valid_payload()
    headers = {"Idempotency-Key": "auth-upload-key-complete-002"}

    create_resp = client.post("/api/v1/sources/uploads", json=payload, headers=headers)
    assert create_resp.status_code == 202
    upload_session_id = create_resp.json()["upload_session_id"]

    complete_resp = client.post(
        "/api/v1/sources/uploads/complete",
        json={
            "upload_session_id": upload_session_id,
            "checksum": "b" * 64,
        },
        headers={"Idempotency-Key": "auth-complete-002"},
    )

    assert complete_resp.status_code == 400
    body = complete_resp.json()
    assert body["code"] == "CHECKSUM_MISMATCH"
    assert "request_id" in body


def test_complete_upload_nonexistent_session_returns_404(auth_source_store):
    repo, client, workspace_id = auth_source_store
    response = client.post(
        "/api/v1/sources/uploads/complete",
        json={
            "upload_session_id": "nonexistent-session",
            "checksum": "0" * 64,
        },
        headers={"Idempotency-Key": "auth-complete-003"},
    )
    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "UPLOAD_SESSION_NOT_FOUND"
    assert "request_id" in body


def test_complete_upload_idempotent(auth_source_store):
    repo, client, workspace_id = auth_source_store
    payload = valid_payload()
    headers = {"Idempotency-Key": "auth-upload-key-complete-003"}

    create_resp = client.post("/api/v1/sources/uploads", json=payload, headers=headers)
    assert create_resp.status_code == 202
    upload_session_id = create_resp.json()["upload_session_id"]
    complete_headers = {"Idempotency-Key": "auth-complete-004"}
    complete_payload = {
        "upload_session_id": upload_session_id,
        "checksum": "0" * 64,
    }

    first = client.post(
        "/api/v1/sources/uploads/complete",
        json=complete_payload,
        headers=complete_headers,
    )
    second = client.post(
        "/api/v1/sources/uploads/complete",
        json=complete_payload,
        headers=complete_headers,
    )

    assert first.status_code == 202
    assert second.status_code == 202
    assert second.json()["source_id"] == first.json()["source_id"]
    assert second.json()["validation_job_id"] == first.json()["validation_job_id"]


def test_presign_upload_returns_upload_url(auth_source_store):
    repo, client, workspace_id = auth_source_store
    payload = valid_payload()
    headers = {"Idempotency-Key": "auth-upload-key-presign-001"}

    create_resp = client.post("/api/v1/sources/uploads", json=payload, headers=headers)
    assert create_resp.status_code == 202
    upload_session_id = create_resp.json()["upload_session_id"]

    presign_resp = client.post(
        "/api/v1/sources/uploads/presign",
        json={
            "upload_session_id": upload_session_id,
            "content_type": "video/mp4",
            "size_bytes": 1048576,
        },
        headers={"Idempotency-Key": "auth-presign-001"},
    )

    assert presign_resp.status_code == 200
    data = presign_resp.json()
    assert "upload_url" in data
    assert "storage_key" in data
    assert "expires_in" in data
    assert data["expires_in"] == 3600


def test_presign_upload_nonexistent_session_returns_404(auth_source_store):
    repo, client, workspace_id = auth_source_store
    response = client.post(
        "/api/v1/sources/uploads/presign",
        json={"upload_session_id": "nonexistent-session", "content_type": "video/mp4", "size_bytes": 1048576},
        headers={"Idempotency-Key": "auth-presign-002"},
    )
    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "UPLOAD_SESSION_NOT_FOUND"
    assert "request_id" in body


def test_get_media_asset_not_found_returns_404(auth_source_store):
    repo, client, workspace_id = auth_source_store
    payload = valid_payload()
    headers = {"Idempotency-Key": "auth-upload-key-media-001"}

    create_resp = client.post("/api/v1/sources/uploads", json=payload, headers=headers)
    assert create_resp.status_code == 202
    # Note: source_id is created but no media asset exists yet

    response = client.get("/api/v1/media-assets/nonexistent-asset")
    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "MEDIA_ASSET_NOT_FOUND"
    assert "request_id" in body


def test_get_media_asset_rejects_foreign_workspace(auth_source_store, monkeypatch):
    """A foreign asset cannot be resolved as the caller's original asset."""
    from app.db.models import MediaAsset, SourceRecord
    from app.core.config import get_settings
    from app.services.auth import issue_access_token

    _, client, _ = auth_source_store
    factory = client.app.dependency_overrides[get_db_session]()
    with factory.begin() as db:
        user = User(email="foreign-owner@example.com", password_hash=hash_password("correct-password"))
        db.add_all([user, Workspace(id="foreign-workspace", name="Foreign")])
        db.flush()
        db.add(WorkspaceMember(user_id=user.id, workspace_id="foreign-workspace", role="owner"))
        foreign = SourceRecord(
            id="foreign-source",
            workspace_id="foreign-workspace",
            title="Private source",
            source_type="upload",
        )
        asset = MediaAsset(
            id="foreign-asset",
            source_id=foreign.id,
            workspace_id=foreign.workspace_id,
            storage_key="private/object",
            checksum="f" * 64,
            container="mp4",
            video_codec="h264",
            duration_ms=1000,
            width=1920,
            height=1080,
            asset_role="original",
        )
        db.add_all([foreign, asset])
        db.flush()
        token = issue_access_token(user, get_settings())

    response = client.get("/api/v1/media-assets/foreign-asset")
    assert response.status_code == 404
    assert response.json()["code"] == "MEDIA_ASSET_NOT_FOUND"
    foreign_client = TestClient(client.app)
    response = foreign_client.get(
        "/api/v1/media-assets/foreign-asset", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["media_asset_id"] == "foreign-asset"


def test_source_creation_requires_authentication():
    """Unauthenticated upload creation must return 401."""
    from app.main import create_app
    from app.core.config import Settings
    from app.db.source_repository import SourceRepository
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from app.db.models import Base

    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    repo = SourceRepository(factory)
    app = create_app(settings=Settings(app_env="test"), source_store=repo)
    from fastapi.testclient import TestClient

    client = TestClient(app)
    payload = valid_payload()
    response = client.post(
        "/api/v1/sources/uploads",
        json=payload,
        headers={"Idempotency-Key": "unauth-upload-001"},
    )
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"