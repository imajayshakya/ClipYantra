"""ClipYantra Database Session Management."""

from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import settings


class DatabaseManager:
    """Manages database connections and sessions."""

    def __init__(self) -> None:
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None

    @property
    def engine(self) -> AsyncEngine:
        """Get or create the async engine."""
        if self._engine is None:
                # Handle case where DATABASE_URL is not configured
                database_url = settings.DATABASE_URL
                if database_url is None:
                    # Return a dummy engine for testing - will fail on actual use
                    self._engine = create_async_engine("sqlite+aiosqlite:///:memory:")
                else:
                    self._engine = create_async_engine(
                        database_url.get_secret_value() if hasattr(database_url, 'get_secret_value') else str(database_url),
                        echo=settings.DEBUG,
                        pool_size=settings.DATABASE_POOL_SIZE,
                        max_overflow=settings.DATABASE_MAX_OVERFLOW,
                        pool_timeout=settings.DATABASE_POOL_TIMEOUT,
                        pool_pre_ping=True,
                        poolclass=NullPool if settings.APP_ENV == "testing" else None,
                    )
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        """Get or create the session factory."""
        if self._session_factory is None:
            self._session_factory = async_sessionmaker(
                bind=self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autoflush=False,
                autocommit=False,
            )
        return self._session_factory

    async def init(self) -> None:
        """Initialize database connection."""
        # Test connection
        async with self.engine.begin() as conn:
            await conn.run_sync(lambda _: None)

    async def close(self) -> None:
        """Close database connections."""
        if self._engine:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get a database session."""
        async with self.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()


# Global database manager instance
db_manager = DatabaseManager()

# Synchronous session for Celery tasks
_sync_engine = None
_sync_session_factory = None


def get_sync_engine():
    """Get or create synchronous engine for Celery tasks."""
    global _sync_engine
    if _sync_engine is None:
        from sqlalchemy import create_engine
        database_url = settings.DATABASE_URL
        if database_url is None:
            # Use SQLite for testing
            _sync_engine = create_engine("sqlite:///:memory:")
        else:
            # Convert async URL to sync
            url = database_url.get_secret_value() if hasattr(database_url, 'get_secret_value') else str(database_url)
            sync_url = url.replace("postgresql+psycopg://", "postgresql://").replace("postgresql+asyncpg://", "postgresql://")
            _sync_engine = create_engine(
                sync_url,
                echo=settings.DEBUG,
                pool_size=settings.DATABASE_POOL_SIZE,
                max_overflow=settings.DATABASE_MAX_OVERFLOW,
                pool_timeout=settings.DATABASE_POOL_TIMEOUT,
                pool_pre_ping=True,
            )
    return _sync_engine


def get_sync_session_factory() -> sessionmaker[Session]:
    """Get or create synchronous session factory for Celery tasks."""
    global _sync_session_factory
    if _sync_session_factory is None:
        _sync_session_factory = sessionmaker(
            bind=get_sync_engine(),
            class_=Session,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
    return _sync_session_factory


def get_sync_session() -> Generator[Session, None, None]:
    """Get a synchronous database session for Celery tasks."""
    session = get_sync_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# Convenience for Celery tasks
def SessionLocal() -> Session:
    """Get a new synchronous database session for Celery tasks."""
    return get_sync_session_factory()()


async def init_db() -> None:
    """Initialize database on application startup."""
    await db_manager.init()


async def close_db() -> None:
    """Close database on application shutdown."""
    await db_manager.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database session."""
    async with db_manager.session() as session:
        yield session
