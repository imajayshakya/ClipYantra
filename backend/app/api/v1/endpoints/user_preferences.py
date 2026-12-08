"""User preferences API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_current_principal, get_db_session
from app.core.exceptions import AuthError
from app.db.models import User
from app.schemas.user_preferences import UserPreferencesRequest, UserPreferencesResponse

router = APIRouter(prefix="/user", tags=["user"])


def _error(status_code: int, code: str, message: str) -> AuthError:
    headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None
    return AuthError(
        code=code,
        message=message,
        status_code=status_code,
        headers=headers,
    )


@router.get("/preferences", response_model=UserPreferencesResponse)
def get_user_preferences(
    principal = Depends(get_current_principal),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> UserPreferencesResponse:
    """Get current user preferences."""
    try:
        with sessions() as db:
            user = db.get(User, principal.user_id)
    except SQLAlchemyError:
        raise _error(503, "AUTHORIZATION_STORE_UNAVAILABLE", "Authorization is unavailable") from None
    if user is None:
        raise _error(401, "AUTHENTICATION_FAILED", "Authentication is required")
    
    # For now, return default (null) since we don't have a preferences column yet
    # In a full implementation, this would be stored in a user_preferences table or JSON column
    return UserPreferencesResponse(default_evaluation_provider=None)


@router.patch("/preferences", response_model=UserPreferencesResponse)
def update_user_preferences(
    request: UserPreferencesRequest,
    principal = Depends(get_current_principal),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> UserPreferencesResponse:
    """Update user preferences."""
    try:
        with sessions() as db:
            user = db.get(User, principal.user_id)
    except SQLAlchemyError:
        raise _error(503, "AUTHORIZATION_STORE_UNAVAILABLE", "Authorization is unavailable") from None
    if user is None:
        raise _error(401, "AUTHENTICATION_FAILED", "Authentication is required")
    
    # Validate provider ID if provided
    if request.default_evaluation_provider is not None:
        # Could validate against registry here, but keeping simple for now
        pass
    
    # For now, just return the request (in full impl, would persist to DB)
    return UserPreferencesResponse(default_evaluation_provider=request.default_evaluation_provider)