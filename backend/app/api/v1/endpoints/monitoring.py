"""MON-001: Monitoring endpoints.

Routes:
  GET  /health          - Combined liveness + readiness with component statuses
  GET  /metrics         - Prometheus-format metrics
  GET  /alert-rules     - List alert rules (workspace-scoped)
  POST /alert-rules     - Create alert rule (workspace-scoped)
  GET  /alert-rules/{rule_id} - Get alert rule by ID
  PUT  /alert-rules/{rule_id} - Update alert rule
  DELETE /alert-rules/{rule_id} - Delete alert rule
  GET  /alert-triggers  - List alert trigger history (workspace-scoped)
  POST /evaluate        - Manually evaluate alert rules (workspace-scoped)
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import PlainTextResponse

from app.api.dependencies import get_current_workspace_id, get_db_session
from app.repositories.alert_rule_repository import AlertRuleRepository
from app.repositories.alert_trigger_repository import AlertTriggerRepository
from app.schemas.monitoring import (
    AlertEvaluateOut,
    AlertRuleCreate,
    AlertRuleOut,
    AlertRuleUpdate,
    AlertTriggerOut,
    HealthResponse,
)
from app.services.alerting import AlertingService
from app.services.health_check import HealthCheckService
from app.services.metrics import metrics_registry

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Combined liveness + readiness check",
    description="Returns combined health status with component statuses for DB, Redis, Celery worker, FFmpeg, and external providers.",
)
async def monitoring_health() -> HealthResponse:
    """Combined liveness and readiness health check."""
    service = HealthCheckService(db_session=None)
    result = await service.run_all()
    return HealthResponse(
        status=result["status"],
        service=result["service"],
        version=result["version"],
        components=result["components"],
    )


@router.get(
    "/metrics",
    response_class=PlainTextResponse,
    summary="Prometheus metrics",
    description="Returns Prometheus-format metrics covering request rate, latency, error rate, queue depth, job success/failure, AI provider latency/cost, FFmpeg render time, and storage usage.",
)
def monitoring_metrics() -> str:
    """Return Prometheus-format metrics text."""
    return metrics_registry.generate_latest().decode("utf-8")


# --- Alert Rule endpoints ---


@router.get(
    "/alert-rules",
    response_model=list[AlertRuleOut],
    summary="List alert rules",
    description="List alert rules for the current workspace.",
)
def list_alert_rules(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
    enabled_only: bool = Query(False),
) -> list[AlertRuleOut]:
    repo = AlertRuleRepository(sessions)
    rules = repo.list(
        workspace_id=workspace_id,
        enabled_only=enabled_only,
    )
    return [AlertRuleOut.model_validate(r) for r in rules]


@router.post(
    "/alert-rules",
    response_model=AlertRuleOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create alert rule",
    description="Create a new alert rule for the current workspace.",
)
def create_alert_rule(
    rule_in: AlertRuleCreate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> AlertRuleOut:
    repo = AlertRuleRepository(sessions)
    rule = repo.create(
        workspace_id=workspace_id,
        name=rule_in.name,
        description=rule_in.description,
        metric=rule_in.metric,
        condition=rule_in.condition,
        threshold=rule_in.threshold,
        severity=rule_in.severity,
        enabled=rule_in.enabled,
        notification_channels=rule_in.notification_channels,
    )
    return AlertRuleOut.model_validate(rule)


@router.get(
    "/alert-rules/{rule_id}",
    response_model=AlertRuleOut,
    summary="Get alert rule by ID",
    description="Get an alert rule by ID within the current workspace.",
)
def get_alert_rule(
    rule_id: str,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> AlertRuleOut:
    repo = AlertRuleRepository(sessions)
    rule = repo.get(rule_id=rule_id, workspace_id=workspace_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    return AlertRuleOut.model_validate(rule)


@router.put(
    "/alert-rules/{rule_id}",
    response_model=AlertRuleOut,
    summary="Update alert rule",
    description="Update an alert rule within the current workspace.",
)
def update_alert_rule(
    rule_id: str,
    rule_in: AlertRuleUpdate,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> AlertRuleOut:
    repo = AlertRuleRepository(sessions)
    updates = rule_in.model_dump(exclude_unset=True)
    rule = repo.update(
        rule_id=rule_id,
        workspace_id=workspace_id,
        updates=updates,
    )
    if rule is None:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    return AlertRuleOut.model_validate(rule)


@router.delete(
    "/alert-rules/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete alert rule",
    description="Delete an alert rule within the current workspace.",
)
def delete_alert_rule(
    rule_id: str,
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> None:
    repo = AlertRuleRepository(sessions)
    deleted = repo.delete(rule_id=rule_id, workspace_id=workspace_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    return None


# --- Alert Trigger endpoints ---


@router.get(
    "/alert-triggers",
    response_model=list[AlertTriggerOut],
    summary="List alert trigger history",
    description="List alert trigger history for the current workspace.",
)
def list_alert_triggers(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
    rule_id: str | None = Query(None),
    limit: int = Query(100, ge=1, le=1000),
) -> list[AlertTriggerOut]:
    repo = AlertTriggerRepository(sessions)
    triggers = repo.list(
        workspace_id=workspace_id,
        rule_id=rule_id,
        limit=limit,
    )
    return [AlertTriggerOut.model_validate(t) for t in triggers]


# --- Alert evaluation ---


@router.post(
    "/evaluate",
    response_model=AlertEvaluateOut,
    summary="Evaluate alert rules",
    description="Manually evaluate all enabled alert rules for the current workspace and persist firing history.",
)
def evaluate_alert_rules(
    workspace_id: str = Depends(get_current_workspace_id),
    sessions: Any = Depends(get_db_session),
) -> AlertEvaluateOut:
    service = AlertingService(sessions=sessions)
    fired = service.evaluate_all_rules(workspace_id=workspace_id)
    return AlertEvaluateOut(fired=fired)


__all__ = ["router"]
