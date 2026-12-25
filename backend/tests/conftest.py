"""ClipYantra Test Configuration and Fixtures."""

import asyncio

import pytest
import pytest_asyncio
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_principal, get_current_workspace_id, get_db_session
from app.db.base import Base
from app.db.session import db_manager, get_db

# Test database URLs (in-memory SQLite for fast tests)
TEST_DATABASE_URL_ASYNC = "sqlite+aiosqlite:///:memory:"
TEST_DATABASE_URL_SYNC = "sqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    """Create a test database engine (async)."""
    engine = create_async_engine(
        TEST_DATABASE_URL_ASYNC,
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.fixture(scope="function")
def test_sync_engine():
    """Create a test database engine (sync)."""
    engine = create_engine(
        TEST_DATABASE_URL_SYNC,
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )

    Base.metadata.create_all(engine)

    yield engine

    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(test_engine) -> AsyncSession:
    """Create a test database session (async)."""
    async_session = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    async with async_session() as session:
        yield session


@pytest.fixture(scope="function")
def sync_db_session(test_sync_engine) -> Session:
    """Create a test database session (sync)."""
    sync_session_factory = sessionmaker(
        bind=test_sync_engine,
        class_=Session,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    session = sync_session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db_session: AsyncSession) -> TestClient:
    """Create a synchronous HTTP client for testing."""

    # Create a test FastAPI app
    test_app = FastAPI()

    # Import routers here to avoid circular imports
    from app.api.v1.endpoints import health, stories, drafts, draft_versions
    test_app.include_router(health.router, prefix="/api/v1")
    test_app.include_router(stories.router, prefix="/api/v1")
    test_app.include_router(drafts.router, prefix="/api/v1")
    test_app.include_router(draft_versions.router, prefix="/api/v1")

    # Override the database dependencies
    async def override_get_db():
        yield db_session

    def override_get_db_session():
        # We need to provide a sync sessionmaker - for tests, we can use a new engine
        sync_engine = create_engine(
            TEST_DATABASE_URL_SYNC,
            echo=False,
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(sync_engine)
        sync_factory = sessionmaker(
            bind=sync_engine,
            class_=Session,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
        return sync_factory

    def override_get_current_workspace_id():
        return "00000000-0000-0000-0000-000000000001"

    def override_get_current_principal():
        from app.services.auth import AuthPrincipal
        return AuthPrincipal(
            user_id="00000000-0000-0000-0000-000000000002",
            workspace_id="00000000-0000-0000-0000-000000000001",
        )

    test_app.dependency_overrides[get_db] = override_get_db
    test_app.dependency_overrides[get_db_session] = override_get_db_session
    test_app.dependency_overrides[get_current_workspace_id] = override_get_current_workspace_id
    test_app.dependency_overrides[get_current_principal] = override_get_current_principal

    with TestClient(test_app) as client:
        yield client

    test_app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def async_client(db_session: AsyncSession) -> AsyncClient:
    """Create an authenticated asynchronous HTTP client for testing."""

    # Create a test FastAPI app
    test_app = FastAPI()

    # Import routers here to avoid circular imports
    from app.api.v1.endpoints import health, stories, drafts, draft_versions
    test_app.include_router(health.router, prefix="/api/v1")
    test_app.include_router(stories.router, prefix="/api/v1")
    test_app.include_router(drafts.router, prefix="/api/v1")
    test_app.include_router(draft_versions.router, prefix="/api/v1")

    # Override the database dependencies
    async def override_get_db():
        yield db_session

    def override_get_db_session():
        # We need to provide a sync sessionmaker - for tests, we can use a new engine
        sync_engine = create_engine(
            TEST_DATABASE_URL_SYNC,
            echo=False,
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(sync_engine)
        sync_factory = sessionmaker(
            bind=sync_engine,
            class_=Session,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
        return sync_factory

    def override_get_current_workspace_id():
        return "00000000-0000-0000-0000-000000000001"

    def override_get_current_principal():
        from app.services.auth import AuthPrincipal
        return AuthPrincipal(
            user_id="00000000-0000-0000-0000-000000000002",
            workspace_id="00000000-0000-0000-0000-000000000001",
        )

    test_app.dependency_overrides[get_db] = override_get_db
    test_app.dependency_overrides[get_db_session] = override_get_db_session
    test_app.dependency_overrides[get_current_workspace_id] = override_get_current_workspace_id
    test_app.dependency_overrides[get_current_principal] = override_get_current_principal

    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    test_app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def unauthenticated_async_client(db_session: AsyncSession) -> AsyncClient:
    """Create an unauthenticated asynchronous HTTP client for testing 401 responses."""

    # Create a test FastAPI app
    test_app = FastAPI()

    # Import routers here to avoid circular imports
    from app.api.v1.endpoints import health, stories, drafts, draft_versions
    test_app.include_router(health.router, prefix="/api/v1")
    test_app.include_router(stories.router, prefix="/api/v1")
    test_app.include_router(drafts.router, prefix="/api/v1")
    test_app.include_router(draft_versions.router, prefix="/api/v1")

    # Register exception handlers for proper error responses
    from app.core.exceptions import register_exception_handlers
    register_exception_handlers(test_app)

    # Override the database dependencies ONLY - no auth overrides
    async def override_get_db():
        yield db_session

    def override_get_db_session():
        # We need to provide a sync sessionmaker - for tests, we can use a new engine
        sync_engine = create_engine(
            TEST_DATABASE_URL_SYNC,
            echo=False,
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(sync_engine)
        sync_factory = sessionmaker(
            bind=sync_engine,
            class_=Session,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
        return sync_factory

    test_app.dependency_overrides[get_db] = override_get_db
    test_app.dependency_overrides[get_db_session] = override_get_db_session

    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    test_app.dependency_overrides.clear()


@pytest.fixture
def sample_source_data():
    """Sample source data for testing."""
    return {
        "name": "Test Source",
        "url": "https://example.com/video.mp4",
        "description": "A test video source",
    }


@pytest.fixture
def sample_media_asset_data():
    """Sample media asset data for testing."""
    return {
        "filename": "test_video.mp4",
        "content_type": "video/mp4",
    }


@pytest.fixture
def workspace_id() -> str:
    """Provide a consistent workspace ID for tests."""
    return "00000000-0000-0000-0000-000000000001"


@pytest.fixture
def auth_headers() -> dict:
    """Provide auth headers for tests."""
    return {
        "Authorization": "Bearer test-token",
        "X-Workspace-ID": "00000000-0000-0000-0000-000000000001",
    }


@pytest.fixture
def sample_media_asset_data():
    """Sample media asset data for testing."""
    return {
        "filename": "test_video.mp4",
        "content_type": "video/mp4",
        "size_bytes": 1024 * 1024 * 10,  # 10MB
        "duration_seconds": 120.5,
        "width": 1920,
        "height": 1080,
        "codec": "h264",
        "bitrate": 5000000,
    }


@pytest_asyncio.fixture
async def source_video_id(db_session: AsyncSession, workspace_id: str) -> str:
    """Create a source video in the database and return its ID."""
    from app.db.models import SourceRecord
    
    source = SourceRecord(
        workspace_id=workspace_id,
        title="Test Source Video",
        source_type="upload",
        status="completed",
        checksum="a" * 64,
    )
    db_session.add(source)
    await db_session.flush()
    await db_session.refresh(source)
    return source.id
