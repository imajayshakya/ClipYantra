"""MON-001: Monitoring/health/metrics/alerting Pydantic schemas."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field, ConfigDict


class ComponentStatus(BaseModel):
    status: str
    detail: Optional[str] = None


class HealthResponse(BaseModel):
    status: str  # healthy | degraded | unavailable
    service: str
    version: str
    components: dict[str, ComponentStatus]


class MetricsResponse(BaseModel):
    content: str
    content_type: str


# --- Alert Rule schemas ---


class AlertRuleBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    metric: str = Field(..., min_length=1, max_length=200)
    condition: str = Field(..., min_length=1, max_length=20)
    threshold: float
    severity: str = Field(default="warning", max_length=20)
    enabled: bool = True
    notification_channels: Optional[str] = None


class AlertRuleCreate(AlertRuleBase):
    pass


class AlertRuleUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    metric: Optional[str] = Field(None, min_length=1, max_length=200)
    condition: Optional[str] = Field(None, min_length=1, max_length=20)
    threshold: Optional[float] = None
    severity: Optional[str] = Field(None, max_length=20)
    enabled: Optional[bool] = None
    notification_channels: Optional[str] = None


class AlertRuleOut(AlertRuleBase):
    id: str
    workspace_id: str
    created_at: str
    updated_at: str

    model_config = ConfigDict(from_attributes=True)


# --- Alert Trigger schemas ---


class AlertTriggerBase(BaseModel):
    rule_id: str
    workspace_id: str
    metric_value: float


class AlertTriggerOut(AlertTriggerBase):
    id: str
    fired_at: str

    model_config = ConfigDict(from_attributes=True)


# --- Evaluation trigger response ---


class AlertEvaluateOut(BaseModel):
    fired: list[dict[str, Any]]


__all__ = [
    "ComponentStatus",
    "HealthResponse",
    "MetricsResponse",
    "AlertRuleBase",
    "AlertRuleCreate",
    "AlertRuleUpdate",
    "AlertRuleOut",
    "AlertTriggerBase",
    "AlertTriggerOut",
    "AlertEvaluateOut",
]
