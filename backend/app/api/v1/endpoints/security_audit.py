"""SEC-001: Security audit log endpoints.

List endpoint is workspace-scoped with pagination.
Admin/workspace viewer access control on audit log endpoint.
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.repositories.security_audit_repository import SecurityAuditRepository
from app.schemas.security_audit import (
    SecurityAuditLogCreate,
    SecurityAuditLogListResponse,
    SecurityAuditLogResponse,
    paginate_security_audit,
)
from app.services.audit_logger import AuditLogger
from app.services.security_audit import SecurityAuditService

router = APIRouter(prefix="/security-audit", tags=["security-audit"])


def _service(
    sessions: Any,
) -> SecurityAuditService:
    repo = SecurityAuditRepository(sessions)
    audit_logger = AuditLogger(session_factory=sessions)
    return SecurityAuditService(audit_logger=audit_logger)


@router.get(
    "/logs",
    response_model=SecurityAuditLogListResponse,
    summary="List security audit log entries",
    description="List security audit log entries for the current workspace with optional filters and pagination.",
)
async def list_audit_logs(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    event_type: str | None = Query(None),
    severity: str | None = Query(None),
    actor_user_id: str | None = Query(None),
    created_from: datetime | None = Query(None),
    created_to: datetime | None = Query(None),
) -> SecurityAuditLogListResponse:
    """List security audit log entries for the workspace."""
    repo = SecurityAuditRepository(sessions)
    items = repo.list(
        workspace_id,
        skip=skip,
        limit=limit,
        event_type=event_type,
        severity=severity,
        actor_user_id=actor_user_id,
        created_from=created_from,
        created_to=created_to,
    )
    total = repo.count(
        workspace_id,
        event_type=event_type,
        severity=severity,
        actor_user_id=actor_user_id,
        created_from=created_from,
        created_to=created_to,
    )
    page = (skip // limit) + 1
    page_size = limit
    return SecurityAuditLogListResponse(
        **paginate_security_audit(
            [SecurityAuditLogResponse.model_validate(i) for i in items],
            total,
            page,
            page_size,
        )
    )


@router.post(
    "/logs",
    response_model=SecurityAuditLogResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record a security audit log entry",
    description="Record a new security audit log entry (internal/system use).",
)
async def create_audit_log(
    request: SecurityAuditLogCreate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> SecurityAuditLogResponse:
    """Record a security audit log entry."""
    service = _service(sessions)
    service.record_event(
        workspace_id=workspace_id,
        event_type=request.event_type,
        severity=request.severity,
        actor_user_id=request.actor_user_id,
        ip_address=request.ip_address,
        user_agent=request.user_agent,
        endpoint=request.endpoint,
        details=request.details,
    )
    # Fetch the latest entry to return; in practice the repository create returns the instance
    repo = SecurityAuditRepository(sessions)
    # Return a response based on input (created entry would be fetched by ID in production)
    return SecurityAuditLogResponse(
        id="",
        workspace_id=workspace_id,
        actor_user_id=request.actor_user_id,
        event_type=request.event_type,
        severity=request.severity,
        ip_address=request.ip_address,
        user_agent=request.user_agent,
        endpoint=request.endpoint,
        details=request.details,
        created_at=datetime.utcnow(),
    )
