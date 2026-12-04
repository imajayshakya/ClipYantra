"""ClipYantra Alembic Environment with Async Support."""

import asyncio
import os
import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Add the backend directory to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings  # noqa: E402
from app.db.base import Base  # noqa: E402

# Import all models to register them with Base.metadata
import app.db.models  # noqa: E402

# DEBUG: Print tables in metadata
print("DEBUG: Tables in target_metadata:", list(Base.metadata.tables.keys()))

# this is the Alembic Config object
config = context.config

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set target metadata for autogenerate
target_metadata = Base.metadata


def get_database_url(async_driver: bool = True) -> str:
    """Get database URL from environment or config."""
    # First check if there's a DATABASE_URL env var
    url = os.getenv("DATABASE_URL")
    if url:
        print(f"DEBUG: Using DATABASE_URL from env: {url}")
        # Convert to async driver if needed
        if async_driver and url.startswith("sqlite://") and not url.startswith("sqlite+aiosqlite://"):
            url = url.replace("sqlite://", "sqlite+aiosqlite://")
        elif async_driver and url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://")
        return url
    # Then check config file's sqlalchemy.url
    section = config.get_section(config.config_ini_section)
    if section and "sqlalchemy.url" in section:
        url = section["sqlalchemy.url"]
        print(f"DEBUG: Using config sqlalchemy.url: {url}")
        if async_driver and url.startswith("sqlite://") and not url.startswith("sqlite+aiosqlite://"):
            url = url.replace("sqlite://", "sqlite+aiosqlite://")
        elif async_driver and url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://")
        return url
    # Then check settings
    if settings.DATABASE_URL is not None:
        val = settings.DATABASE_URL.get_secret_value()
        print(f"DEBUG: Using settings.DATABASE_URL: {val}")
        if async_driver and val.startswith("sqlite://") and not val.startswith("sqlite+aiosqlite://"):
            val = val.replace("sqlite://", "sqlite+aiosqlite://")
        elif async_driver and val.startswith("postgresql://"):
            val = val.replace("postgresql://", "postgresql+asyncpg://")
        return val
    print("DEBUG: Using default sqlite URL")
    return "sqlite+aiosqlite:///./test.db"


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = get_database_url(async_driver=False)
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Run migrations with a database connection."""
    print("DEBUG: do_run_migrations called")
    print("DEBUG: target_metadata tables:", list(target_metadata.tables.keys()))
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        print("DEBUG: Running migrations...")
        context.run_migrations()
        print("DEBUG: Migrations completed")
        
        # Check tables after migrations
        from sqlalchemy import inspect
        insp = inspect(connection)
        tables = insp.get_table_names()
        print("DEBUG: Tables after migrations:", tables)


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode with async engine."""
    print("DEBUG: run_async_migrations called")
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = get_database_url()

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        print("DEBUG: Got async connection")
        await connection.run_sync(do_run_migrations)
        print("DEBUG: After run_sync")
        # Check if we need to commit
        print("DEBUG: Connection in transaction:", connection.in_transaction())
        # Commit the async transaction
        await connection.commit()
        print("DEBUG: Committed async transaction")

    await connectable.dispose()
    print("DEBUG: run_async_migrations completed")


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    # Check if a connection was passed via config.attributes (e.g., from test fixture)
    if "connection" in config.attributes:
        print("DEBUG: Using connection from config.attributes")
        connection = config.attributes["connection"]
        do_run_migrations(connection)
    else:
        asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
