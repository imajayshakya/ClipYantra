"""Bounded owner authentication; workspace authority always comes from the database."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import User, WorkspaceMember

class InvalidToken(ValueError):
    pass


@dataclass(frozen=True)
class AuthPrincipal:
    user_id: str
    workspace_id: str


def hash_password(password: str) -> str:
    """Bcrypt intentionally accepts at most 72 password bytes."""
    if not password or len(password.encode()) > 72:
        raise ValueError("Password must contain between 1 and 72 UTF-8 bytes")
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(password: str, password_hash: str) -> bool:
    if len(password.encode()) > 72:
        return False
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def issue_access_token(user: User, settings: Settings, *, now: datetime | None = None) -> str:
    now = now or datetime.now(UTC)
    claims = {
        "sub": user.id,
        "iss": settings.auth_token_issuer,
        "aud": settings.auth_token_audience,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(claims, settings.secret_key, algorithm="HS256")


def decode_access_token(token: str, settings: Settings) -> str:
    try:
        claims: dict[str, Any] = jwt.decode(
            token,
            settings.secret_key,
            algorithms=["HS256"],
            issuer=settings.auth_token_issuer,
            audience=settings.auth_token_audience,
            options={"require_sub": True, "require_exp": True, "require_iat": True},
        )
    except JWTError as exc:
        raise InvalidToken from exc
    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject.strip() or len(subject) > 36:
        raise InvalidToken
    return subject


def resolve_owner(db: Session, user_id: str) -> AuthPrincipal:
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise InvalidToken
    workspace_ids = db.scalars(
        select(WorkspaceMember.workspace_id).where(
            WorkspaceMember.user_id == user_id,
            WorkspaceMember.role == "owner",
            WorkspaceMember.is_active.is_(True),
        )
    ).all()
    if len(workspace_ids) != 1:
        raise PermissionError("An active owner must have exactly one workspace")
    return AuthPrincipal(user_id=user_id, workspace_id=workspace_ids[0])
