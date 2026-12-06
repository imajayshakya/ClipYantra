"""API Dependencies for ClipYantra."""

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthError
from app.db.session import get_sync_session_factory
from app.services.auth import AuthPrincipal, InvalidToken, decode_access_token, resolve_owner
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker


def get_db_session() -> sessionmaker[Session]:
    """
    FastAPI dependency providing a synchronous database session factory.
    Used by scene detection endpoints that run synchronous Celery-compatible code.
    """
    return get_sync_session_factory()


_bearer = HTTPBearer(auto_error=False)


def _authentication_error(status_code: int, code: str, message: str) -> AuthError:
    headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None
    return AuthError(
        code=code,
        message=message,
        status_code=status_code,
        headers=headers,
    )


def get_current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    sessions: sessionmaker[Session] = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> AuthPrincipal:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _authentication_error(401, "AUTHENTICATION_FAILED", "Authentication is required")
    try:
        user_id = decode_access_token(credentials.credentials, settings)
        with sessions() as db:
            return resolve_owner(db, user_id)
    except (InvalidToken, PermissionError):
        raise _authentication_error(
            401, "AUTHENTICATION_FAILED", "Authentication is required"
        ) from None
    except SQLAlchemyError:
        raise _authentication_error(
            503, "AUTHORIZATION_STORE_UNAVAILABLE", "Authorization is unavailable"
        ) from None


def get_current_workspace_id(
    principal: AuthPrincipal = Depends(get_current_principal),
) -> str:
    return principal.workspace_id
