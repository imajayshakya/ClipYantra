"""SEC-001: Security audit repository.

CRUD for security_audit_log table with workspace isolation.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import SecurityAuditLog


class SecurityAuditRepository:
    """Repository for security audit log entries."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    def create(self, **kwargs: Any) -> SecurityAuditLog:
        """Create a new security audit log entry."""
        with self.sessions.begin() as db:
            instance = SecurityAuditLog(**kwargs)
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get(
        self, log_id: str, *, workspace_id: str
    ) -> SecurityAuditLog | None:
        """Get a single audit log entry by ID within a workspace."""
        with self.sessions.begin() as db:
            query = select(SecurityAuditLog).where(
                SecurityAuditLog.id == log_id,
                SecurityAuditLog.workspace_id == workspace_id,
            )
            result = db.execute(query)
            return result.scalar_one_or_none()

    def list(
        self,
        workspace_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        event_type: str | None = None,
        severity: str | None = None,
        actor_user_id: str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
    ) -> list[SecurityAuditLog]:
        """List audit log entries for a workspace with optional filters."""
        with self.sessions.begin() as db:
            query = select(SecurityAuditLog).where(
                SecurityAuditLog.workspace_id == workspace_id
            )
            if event_type is not None:
                query = query.where(SecurityAuditLog.event_type == event_type)
            if severity is not None:
                query = query.where(SecurityAuditLog.severity == severity)
            if actor_user_id is not None:
                query = query.where(SecurityAuditLog.actor_user_id == actor_user_id)
            if created_from is not None:
                query = query.where(SecurityAuditLog.created_at >= created_from)
            if created_to is not None:
                query = query.where(SecurityAuditLog.created_at <= created_to)
            query = (
                query.order_by(SecurityAuditLog.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            result = db.execute(query)
            return list(result.scalars().all())

    def count(
        self,
        workspace_id: str,
        *,
        event_type: str | None = None,
        severity: str | None = None,
        actor_user_id: str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
    ) -> int:
        """Count audit log entries for a workspace with optional filters."""
        with self.sessions.begin() as db:
            query = select(func.count(SecurityAuditLog.id)).where(
                SecurityAuditLog.workspace_id == workspace_id
            )
            if event_type is not None:
                query = query.where(SecurityAuditLog.event_type == event_type)
            if severity is not None:
                query = query.where(SecurityAuditLog.severity == severity)
            if actor_user_id is not None:
                query = query.where(SecurityAuditLog.actor_user_id == actor_user_id)
            if created_from is not None:
                query = query.where(SecurityAuditLog.created_at >= created_from)
            if created_to is not None:
                query = query.where(SecurityAuditLog.created_at <= created_to)
            result = db.execute(query)
            return result.scalar_one()
