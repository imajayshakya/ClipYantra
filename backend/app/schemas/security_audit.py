"""SEC-001: Security audit log schemas.

Pydantic validation at API boundaries for security audit log endpoints.
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SecurityEventType = Literal[
    "auth_failure",
    "rate_limit_hit",
    "suspicious_activity",
    "login_success",
    "login_failure",
    "token_refresh",
    "permission_denied",
    "csrf_validation_failed",
]

SecuritySeverity = Literal["info", "warning", "error", "critical"]


class SecurityAuditLogCreate(BaseModel):
    """Request to record a security audit log entry."""

    model_config = ConfigDict(extra="forbid")

    actor_user_id: str | None = Field(
        None, description="ID of the user associated with the event (optional)"
    )
    event_type: SecurityEventType = Field(..., description="Type of security event")
    severity: SecuritySeverity = Field(
        default="info", description="Severity level of the event"
    )
    ip_address: str | None = Field(None, description="Client IP address")
    user_agent: str | None = Field(None, description="Client user agent string")
    endpoint: str | None = Field(None, description="API endpoint involved")
    details: dict[str, Any] = Field(
        default_factory=dict, description="Event metadata (sensitive fields redacted)"
    )


class SecurityAuditLogResponse(BaseModel):
    """Response for a single security audit log entry."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    actor_user_id: str | None = None
    event_type: SecurityEventType
    severity: SecuritySeverity
    ip_address: str | None = None
    user_agent: str | None = None
    endpoint: str | None = None
    details: dict[str, Any]
    created_at: datetime


class SecurityAuditLogListResponse(BaseModel):
    """Paginated list of security audit log entries."""

    model_config = ConfigDict(from_attributes=True)

    items: list[SecurityAuditLogResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool


def paginate_security_audit(
    items: list[Any], total: int, page: int, page_size: int
) -> dict[str, Any]:
    """Build a paginated response dict for security audit logs."""
    total_pages = (total + page_size - 1) // page_size
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1,
    }
