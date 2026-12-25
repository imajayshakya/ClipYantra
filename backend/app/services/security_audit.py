"""SEC-001: Security audit service.

Records security events such as authentication failures, rate limit hits,
and suspicious activity. Redacts sensitive data (API keys, tokens) from
audit log details before persistence.
"""

import re
from typing import Any

from app.services.audit_logger import AuditLogger


# Patterns for sensitive fields to redact
SENSITIVE_FIELDS = {
    "api_key",
    "apikey",
    "api-key",
    "access_token",
    "accesstoken",
    "access-token",
    "refresh_token",
    "refreshtoken",
    "refresh-token",
    "secret",
    "password",
    "passwd",
    "token",
    "authorization",
    "client_secret",
    "clientsecret",
    "client-secret",
}

SENSITIVE_FIELD_RE = re.compile(
    r"(" + "|".join(re.escape(f) for f in SENSITIVE_FIELDS) + r")\s*[:=]\s*([^,\s}]+)",
    re.IGNORECASE,
)


def redact_sensitive_data(details: dict[str, Any]) -> dict[str, Any]:
    """Redact sensitive values from audit log details.

    Returns a new dict with sensitive fields replaced by "[REDACTED]".
    """
    redacted: dict[str, Any] = {}
    for key, value in details.items():
        if key.lower() in SENSITIVE_FIELDS:
            redacted[key] = "[REDACTED]"
        elif isinstance(value, dict):
            redacted[key] = redact_sensitive_data(value)
        elif isinstance(value, str):
            redacted[key] = SENSITIVE_FIELD_RE.sub(r"\1=[REDACTED]", value)
        else:
            redacted[key] = value
    return redacted


class SecurityAuditService:
    """Service for recording security audit events."""

    def __init__(self, audit_logger: AuditLogger) -> None:
        self.audit_logger = audit_logger

    def record_auth_failure(
        self,
        *,
        workspace_id: str,
        actor_user_id: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        endpoint: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Record an authentication failure event."""
        safe_details = redact_sensitive_data(details or {})
        self.audit_logger.log(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            event_type="auth_failure",
            severity="warning",
            ip_address=ip_address,
            user_agent=user_agent,
            endpoint=endpoint,
            details=safe_details,
        )

    def record_rate_limit_hit(
        self,
        *,
        workspace_id: str,
        actor_user_id: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        endpoint: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Record a rate limit hit event."""
        safe_details = redact_sensitive_data(details or {})
        self.audit_logger.log(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            event_type="rate_limit_hit",
            severity="warning",
            ip_address=ip_address,
            user_agent=user_agent,
            endpoint=endpoint,
            details=safe_details,
        )

    def record_suspicious_activity(
        self,
        *,
        workspace_id: str,
        actor_user_id: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        endpoint: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Record a suspicious activity event."""
        safe_details = redact_sensitive_data(details or {})
        self.audit_logger.log(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            event_type="suspicious_activity",
            severity="error",
            ip_address=ip_address,
            user_agent=user_agent,
            endpoint=endpoint,
            details=safe_details,
        )

    def record_event(
        self,
        *,
        workspace_id: str,
        event_type: str,
        severity: str = "info",
        actor_user_id: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        endpoint: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Record a generic security event."""
        safe_details = redact_sensitive_data(details or {})
        self.audit_logger.log(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            event_type=event_type,
            severity=severity,
            ip_address=ip_address,
            user_agent=user_agent,
            endpoint=endpoint,
            details=safe_details,
        )
