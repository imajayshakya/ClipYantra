"""Explicit development/test owner provisioning; never a public registration endpoint."""

import logging
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import User, Workspace, WorkspaceMember
from app.services.auth import hash_password

logger = logging.getLogger(__name__)


def ensure_development_owner(session: Session) -> None:
    settings = get_settings()
    if not settings.bootstrap_owner_email or not settings.bootstrap_owner_password:
        return
    if settings.app_env.lower() == "production":
        logger.error("Owner bootstrap must not be configured in production")
        return
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", settings.bootstrap_owner_email):
        logger.error("Ignoring invalid bootstrap owner email")
        return
    email = settings.bootstrap_owner_email.lower()
    try:
        workspace_id = str(settings.default_workspace_id)
        workspace = session.get(Workspace, workspace_id)
        if workspace is None:
            session.add(Workspace(id=workspace_id, name="Development workspace"))
            session.flush()
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                password_hash=hash_password(settings.bootstrap_owner_password),
            )
            session.add(user)
            session.flush()
        membership = session.scalar(
            select(WorkspaceMember).where(
                WorkspaceMember.user_id == user.id,
                WorkspaceMember.workspace_id == workspace_id,
            )
        )
        if membership is None:
            session.add(
                WorkspaceMember(user_id=user.id, workspace_id=workspace_id, role="owner")
            )
        elif not membership.is_active or membership.role != "owner":
            membership.is_active = True
            membership.role = "owner"
        session.commit()
    except Exception:
        session.rollback()
        logger.exception("Development owner bootstrap failed")
