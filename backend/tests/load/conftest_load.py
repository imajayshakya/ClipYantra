"""Pytest fixtures for ClipYantra load testing (LOD-001).

Provides shared fixtures for load test test data: sources, jobs, users,
workspaces, and drafts. All data is synthetic and isolated to a dedicated
load-test workspace. No production data or real user credentials are used.

Uses synchronous SQLite sessions only to avoid async/sync engine deadlocks
on Windows when both target the same SQLite file.
"""

import os
import tempfile
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_principal, get_current_workspace_id, get_db_session
from app.db.session import get_db
from app.db.base import Base
from app.services.auth import AuthPrincipal

# Test database URL (file-based SQLite for sync sessions)
TEST_DB_PATH = os.path.join(tempfile.gettempdir(), "clipyantra_load_test.db")
TEST_DATABASE_URL_SYNC = f"sqlite:///{TEST_DB_PATH}"

# Dedicated load-test workspace and user IDs (no real credentials)
LOAD_TEST_WORKSPACE_ID = "00000000-0000-0000-0000-000000000001"
LOAD_TEST_USER_ID = "00000000-0000-0000-0000-000000000002"

LOAD_TEST_API_PREFIX = "/api/v1"


def _enable_wal_sync(engine):
    """Enable WAL mode on a sync engine for cross-connection visibility."""
    with engine.connect() as conn:
        conn.execute(text("PRAGMA journal_mode=WAL"))
        conn.commit()


@pytest.fixture(scope="function")
def db_session() -> Session:
    """Create a test database session (sync)."""
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)

    engine = create_engine(
        TEST_DATABASE_URL_SYNC,
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    _enable_wal_sync(engine)
    Base.metadata.create_all(engine)

    session_factory = sessionmaker(
        bind=engine,
        class_=Session,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()
        if os.path.exists(TEST_DB_PATH):
            os.remove(TEST_DB_PATH)


def make_load_test_app(db_session: Session) -> FastAPI:
    """Build a FastAPI app configured for load testing.

    Includes health, transcription, processing, publishing, renders, and
    monitoring routers with load-test dependency overrides (dedicated
    workspace/user, no real credentials). Both async (get_db) and sync
    (get_db_session) DB dependencies share the same sync session so sync
    operations see data committed within the test session.
    """
    from app.api.v1.endpoints import (
        health,
        monitoring,
        processing,
        publishing,
        renders,
        transcription,
    )

    test_app = FastAPI()

    # Health endpoints (router has no internal prefix)
    test_app.include_router(health.router, prefix="/health")
    # Monitoring endpoints (router has internal prefix="/monitoring")
    test_app.include_router(monitoring.router, prefix="/api/v1")
    # Transcription endpoints (router has internal prefix="/media-assets")
    test_app.include_router(transcription.router, prefix="/api/v1")
    # Processing endpoints (router has internal prefix="/sources", jobs_router has "/jobs")
    test_app.include_router(processing.router, prefix="/api/v1")
    test_app.include_router(processing.jobs_router, prefix="/api/v1")
    # Publishing endpoints (router has internal prefix="/publishing")
    test_app.include_router(publishing.router, prefix="/api/v1")
    # Renders endpoints (router has internal prefix="/drafts")
    test_app.include_router(renders.router, prefix="/api/v1")

    def override_get_db():
        yield db_session

    # Sync session factory bound to the same engine as db_session so sync
    # operations see data committed by the test session.
    _sync_engine = db_session.bind
    _sync_factory = sessionmaker(
        bind=_sync_engine,
        class_=Session,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    def override_get_db_session():
        # Same sync factory: sync ops see data committed by test session
        return _sync_factory

    def override_get_current_workspace_id():
        return LOAD_TEST_WORKSPACE_ID

    def override_get_current_principal():
        return AuthPrincipal(
            user_id=LOAD_TEST_USER_ID,
            workspace_id=LOAD_TEST_WORKSPACE_ID,
        )

    test_app.dependency_overrides[get_db] = override_get_db
    test_app.dependency_overrides[get_db_session] = override_get_db_session
    test_app.dependency_overrides[get_current_workspace_id] = override_get_current_workspace_id
    test_app.dependency_overrides[get_current_principal] = override_get_current_principal

    return test_app


@pytest.fixture
def load_test_headers() -> dict:
    """Provide headers for load test requests (no real tokens/PII)."""
    return {
        "Content-Type": "application/json",
        "X-Workspace-ID": LOAD_TEST_WORKSPACE_ID,
        "Authorization": "Bearer load-test-token",
    }


@pytest.fixture
def load_test_workspace_id() -> str:
    """Provide the dedicated load-test workspace ID."""
    return LOAD_TEST_WORKSPACE_ID


@pytest.fixture
def load_test_user_id() -> str:
    """Provide the load-test user ID."""
    return LOAD_TEST_USER_ID


@pytest.fixture
def sample_source_payload() -> dict:
    """Synthetic source payload for load tests (public-domain placeholder)."""
    return {
        "filename": "synthetic-load-test.mp4",
        "content_type": "video/mp4",
        "size_bytes": 1024 * 1024 * 10,
        "duration_seconds": 120,
    }


@pytest.fixture
def sample_transcribe_payload() -> dict:
    """Synthetic transcription request payload."""
    return {
        "language": "en",
        "diarization": False,
        "word_alignments": False,
    }


@pytest.fixture
def sample_render_payload() -> dict:
    """Synthetic render request payload."""
    return {
        "variant": "9:16",
        "output_dir": "/renders/load-test",
    }


@pytest.fixture
def sample_processing_payload() -> dict:
    """Synthetic processing job request payload."""
    return {
        "source_video_id": "00000000-0000-0000-0000-000000000000",
        "priority": 0,
    }