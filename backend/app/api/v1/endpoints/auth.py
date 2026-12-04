"""Minimal owner login; no public registration or workspace administration."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_current_principal, get_db_session
from app.api.schemas import ErrorResponse
from app.core.config import Settings, get_settings
from app.db.models import User
from app.schemas.auth import LoginRequest, PrincipalResponse, TokenResponse
from app.services.auth import AuthPrincipal, issue_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])


def _error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail=ErrorResponse(code=code, message=message).model_dump(mode="json"),
        headers={"WWW-Authenticate": "Bearer"} if status_code == 401 else None,
    )


@router.post("/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    sessions: sessionmaker[Session] = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    try:
        with sessions() as db:
            user = db.scalar(select(User).where(User.email == str(request.email).lower()))
            password_hash = user.password_hash if user is not None and user.is_active else None
    except SQLAlchemyError:
        raise _error(503, "AUTHORIZATION_STORE_UNAVAILABLE", "Authorization is unavailable") from None
    if password_hash is None or not verify_password(request.password, password_hash):
        raise _error(401, "AUTHENTICATION_FAILED", "Invalid email or password")
    assert user is not None
    return TokenResponse(
        access_token=issue_access_token(user, settings),
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=PrincipalResponse)
def me(
    principal: AuthPrincipal = Depends(get_current_principal),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> PrincipalResponse:
    try:
        with sessions() as db:
            user = db.get(User, principal.user_id)
    except SQLAlchemyError:
        raise _error(503, "AUTHORIZATION_STORE_UNAVAILABLE", "Authorization is unavailable") from None
    if user is None:
        raise _error(401, "AUTHENTICATION_FAILED", "Authentication is required")
    return PrincipalResponse(user_id=user.id, workspace_id=principal.workspace_id, email=user.email)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout() -> None:
    """Stateless bearer tokens expire naturally; no refresh-token session is issued."""
