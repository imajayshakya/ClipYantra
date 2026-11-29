"""API Dependencies for ClipYantra."""

from collections.abc import Generator

from fastapi import Header
from sqlalchemy.orm import Session, sessionmaker

from app.db.session import get_sync_session_factory


def get_db_session() -> sessionmaker[Session]:
    """
    FastAPI dependency providing a synchronous database session factory.
    Used by scene detection endpoints that run synchronous Celery-compatible code.
    """
    return get_sync_session_factory()


# Default workspace ID for development/testing
# In production, this would be extracted from authentication/authorization context
DEFAULT_WORKSPACE_ID = "00000000-0000-0000-0000-000000000001"


def get_current_workspace_id(
    x_workspace_id: str | None = Header(None, alias="X-Workspace-ID"),
) -> str:
    """
    Extract workspace ID from request header.
    
    In production, this should be derived from authenticated user context.
    For development, accepts X-Workspace-ID header or returns default.
    """
    if x_workspace_id:
        return x_workspace_id
    return DEFAULT_WORKSPACE_ID
