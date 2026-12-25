"""SEC-001: Audit logger service.

Persists security audit log entries with workspace isolation.
Uses the security_audit_repository for CRUD operations.
"""

from datetime import UTC, datetime
from typing import Any

from app.db.session import get_sync_session_factory
from app.repositories.security_audit_repository import SecurityAuditRepository


class AuditLogger:
    """Persistence layer for security audit log entries."""

    def __init__(self, session_factory=None) -> None:
        self.session_factory = session_factory or get_sync_session_factory()
        self.repository = SecurityAuditRepository(self.session_factory)

    def log(
        self,
        *,
        workspace_id: str,
        actor_user_id: str | None = None,
        event_type: str,
        severity: str = "info",
        ip_address: str | None = None,
        user_agent: str | None = None,
        endpoint: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Persist a security audit log entry scoped to a workspace."""
        self.repository.create(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            event_type=event_type,
            severity=severity,
            ip_address=ip_address,
            user_agent=user_agent,
            endpoint=endpoint,
            details=details or {},
            created_at=datetime.now(UTC),
        )
