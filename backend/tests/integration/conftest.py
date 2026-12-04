"""Shared test fixtures for integration tests."""

import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.config import Config
from alembic import command
from celery import Celery
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_db_session
from app.db.models import (
    MediaAsset,
    OutboxEvent,
    ProcessingJob,
    Scene,
    SourceRecord,
    SourceRights,
    User,
    Workspace,
    WorkspaceMember,
)
from app.services.auth import hash_password
from app.dispatch_outbox import celery_sender
from app.main import create_app
from app.services.outbox_dispatcher import OutboxDispatcher
from app.services.scene_detector import SceneDetector
from app.services import scene_detection_job as worker


@pytest.fixture(params=["sqlite", "postgres"])
def sessions(request: pytest.FixtureRequest, tmp_path: Path) -> sessionmaker[Session]:
    pg = request.param == "postgres"
    url = (
        os.environ.get("CLIPYANTRA_TEST_POSTGRES_URL")
        if pg
        else f"sqlite:///{tmp_path / 'scenes.db'}"
    )
    if not url:
        pytest.skip("dedicated CLIPYANTRA_TEST_POSTGRES_URL not supplied")
    schema = "scene_" + uuid4().hex
    admin = create_engine(url)
    if pg:
        assert admin.dialect.name == "postgresql"
        with admin.begin() as c:
            c.exec_driver_sql(f"CREATE SCHEMA {schema}")
    engine = (
        create_engine(url, connect_args={"options": "-csearch_path=" + schema}) if pg else admin
    )
    try:
        root = Path(__file__).resolve().parents[2]
        cfg = Config(str(root / "alembic.ini"))
        cfg.set_main_option("script_location", str(root / "alembic"))
        with engine.begin() as c:
            cfg.attributes["connection"] = c
            command.upgrade(cfg, "head")
        yield sessionmaker(engine)
    finally:
        engine.dispose()
        if pg:
            with admin.begin() as c:
                c.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
            admin.dispose()


@pytest.fixture
def seeded(
    sessions: sessionmaker[Session], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    with sessions.begin() as db:
        db.add_all(
            [
                Workspace(id="one", name="Fixture workspace one"),
                Workspace(id="two", name="Fixture workspace two"),
                User(
                    id="fixture-owner",
                    email="fixture-owner@example.test",
                    password_hash=hash_password("fixture-password"),
                ),
                User(
                    id="foreign-owner",
                    email="foreign-owner@example.test",
                    password_hash=hash_password("fixture-password"),
                ),
                WorkspaceMember(workspace_id="one", user_id="fixture-owner"),
                WorkspaceMember(workspace_id="two", user_id="foreign-owner"),
            ]
        )
        db.execute(
            SourceRecord.__table__.insert().values(
                id="source", workspace_id="one", title="Synthetic", source_type="local_upload"
            )
        )
        db.add(SourceRights(source_id="source", rights_declaration="owned"))
        db.add(
            MediaAsset(
                id="asset",
                source_id="source",
                workspace_id="one",
                storage_key="input.mp4",
                checksum="0" * 64,
                container="mp4",
                video_codec="h264",
                width=16,
                height=16,
                duration_ms=2000,
                asset_role="original",
            )
        )
    (tmp_path / "input.mp4").write_bytes(b"synthetic detector fixture")
    
    # Create a test Celery app that uses memory:// broker with always_eager
    test_celery = Celery(
        "test-scene-worker",
        broker="memory://",
        backend="cache+memory://",
        include=["app.services.scene_detection_job"],
    )
    test_celery.conf.task_default_queue = "clipyantra.processing.v1"
    test_celery.conf.task_always_eager = True  # Run tasks synchronously in tests
    test_celery.conf.task_eager_propagates = True  # Propagate exceptions
    test_celery.conf.task_store_eager_result = True  # Store results for eager tasks
    
    # Set as current app BEFORE importing modules that use @shared_task
    Celery.set_current(test_celery)
    
    # Now import worker and monkeypatch settings
    from app.services import scene_detection_job as worker
    settings = worker.get_settings().model_copy(
        update={"storage_backend": "local", "storage_local_root": str(tmp_path), "celery_broker_url": "memory://", "celery_result_backend": "cache+memory://"}
    )
    monkeypatch.setattr(worker, "get_settings", lambda: settings)
    monkeypatch.setattr(worker, "get_sync_session_factory", lambda: sessions)
    # celery_sender resolves its session factory lazily; keep it on the test database
    import app.dispatch_outbox as dispatch_module
    monkeypatch.setattr(dispatch_module, "get_sync_session_factory", lambda: sessions)
    # Also monkeypatch the get_settings used in the API endpoints
    import app.core.config as config_module
    monkeypatch.setattr(config_module, "get_settings", lambda: settings)
    import app.api.v1.endpoints.scenes as scenes_module
    monkeypatch.setattr(scenes_module, "get_settings", lambda: settings)
    
    # Create app AFTER Celery apps are configured
    app = create_app()
    app.dependency_overrides[get_db_session] = lambda: sessions
    
    client = TestClient(app)
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "fixture-owner@example.test", "password": "fixture-password"},
    )
    assert login.status_code == 200, login.text
    client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"

    return sessions, client, test_celery


# Shared constants
PATH = "/api/v1/sources/asset/scenes"
SCENES_PATH = "/api/v1/scenes"
PARAMS = {"extract_keyframes": False}


def client_for(seeded: tuple[Session, TestClient, Celery]) -> TestClient:
    return seeded[1]


def submit(client: TestClient) -> dict:
    response = client.post(PATH + "/detect", json=PARAMS)
    assert response.status_code == 202, response.text
    return response.json()
