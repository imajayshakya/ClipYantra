"""BKP-001: Backup failure alerting service.

Logs failed backups and verification failures via SEC-001 security_audit_log
for audit trail. Sensitive data is redacted before persistence.
"""

from datetime import UTC, datetime
from typing import Any

from app.db.session import get_sync_session_factory
from app.services.audit_logger import AuditLogger
from app.services.security_audit import SecurityAuditService


class BackupAlertingService:
    """Logs backup failures and verification failures as security audit events."""

    def __init__(self, session_factory=None) -> None:
        self.session_factory = session_factory or get_sync_session_factory()
        audit_logger = AuditLogger(session_factory=session_factory)
        self.security_audit = SecurityAuditService(audit_logger=audit_logger)

    def record_backup_failure(
        self,
        *,
        workspace_id: str,
        backup_id: str,
        error_message: str,
        actor_user_id: str | None = None,
    ) -> None:
        """Record a backup failure as a security audit event."""
        safe_details = {
            "backup_id": backup_id,
            "error": error_message[:500],  # truncate, no PII expected
        }
        self.security_audit.record_event(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            event_type="backup_failure",
            severity="error",
            endpoint="/api/v1/backups",
            details=safe_details,
        )

    def record_verification_failure(
        self,
        *,
        workspace_id: str,
        backup_id: str,
        verification_id: str,
        error_message: str,
        actor_user_id: str | None = None,
    ) -> None:
        """Record a restore verification failure as a security audit event."""
        safe_details = {
            "backup_id": backup_id,
            "verification_id": verification_id,
            "error": error_message[:500],
        }
        self.security_audit.record_event(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            event_type="backup_verification_failure",
            severity="error",
            endpoint="/api/v1/backups",
            details=safe_details,
        )

    def record_backup_success(
        self,
        *,
        workspace_id: str,
        backup_id: str,
        backup_type: str,
        actor_user_id: str | None = None,
    ) -> None:
        """Record a successful backup as an info audit event."""
        self.security_audit.record_event(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            event_type="backup_success",
            severity="info",
            endpoint="/api/v1/backups",
            details={"backup_id": backup_id, "backup_type": backup_type},
        )

    def record_retention_prune(
        self,
        *,
        workspace_id: str,
        pruned_count: int,
        pruned_backup_ids: list[str],
        actor_user_id: str | None = None,
    ) -> None:
        """Record a retention pruning event as an info audit event."""
        self.security_audit.record_event(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            event_type="backup_retention_prune",
            severity="info",
            endpoint="/api/v1/backups/retention",
            details={
                "pruned_count": pruned_count,
                "pruned_backup_ids": pruned_backup_ids[:50],  # limit list size
            },
        )
