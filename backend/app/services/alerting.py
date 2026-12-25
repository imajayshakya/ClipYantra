"""MON-001: Alert rule evaluation and firing history persistence.

Evaluates alert rules against current metric values, compares thresholds, and
persists firing history to the alert_trigger table.

Supported alert conditions (per MON-001 alert definitions):
  - High error rate
  - Queue backlog
  - Failed job rate
  - Provider outage
  - Disk/storage low
  - DB connection pool exhaustion
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.repositories.alert_rule_repository import AlertRuleRepository
from app.repositories.alert_trigger_repository import AlertTriggerRepository


class AlertEvaluationError(Exception):
    """Raised when alert rule evaluation fails."""


class AlertingService:
    """Evaluates alert rules and persists firing history."""

    def __init__(
        self,
        sessions: sessionmaker | None = None,
        metric_provider: dict[str, float] | None = None,
    ) -> None:
        self.sessions = sessions
        self.rule_repo = AlertRuleRepository(sessions)
        self.trigger_repo = AlertTriggerRepository(sessions)
        # metric_provider maps metric name -> current value (injected in tests)
        self.metric_provider = metric_provider or {}

    def _evaluate_condition(
        self, metric_value: float, condition: str, threshold: float
    ) -> bool:
        """Compare a metric value against a threshold given a condition."""
        if condition == "gt":
            return metric_value > threshold
        if condition == "gte":
            return metric_value >= threshold
        if condition == "lt":
            return metric_value < threshold
        if condition == "lte":
            return metric_value <= threshold
        if condition == "eq":
            return metric_value == threshold
        if condition == "neq":
            return metric_value != threshold
        raise AlertEvaluationError(f"Unknown condition: {condition}")

    def evaluate_rule(
        self, rule_id: str, workspace_id: str
    ) -> dict[str, Any] | None:
        """Evaluate a single alert rule.

        Returns a trigger dict if the rule fired, otherwise None.
        """
        rule = self.rule_repo.get_by_id(rule_id)
        if rule is None:
            return None
        if rule.workspace_id != workspace_id:
            return None
        if not rule.enabled:
            return None

        metric_value = self.metric_provider.get(rule.metric, 0.0)
        fired = self._evaluate_condition(
            metric_value, rule.condition, rule.threshold
        )

        if not fired:
            return None

        trigger = self.trigger_repo.create(
            rule_id=str(rule.id),
            workspace_id=rule.workspace_id,
            metric_value=metric_value,
        )
        return {
            "trigger_id": str(trigger.id),
            "rule_id": str(rule.id),
            "workspace_id": rule.workspace_id,
            "metric": rule.metric,
            "condition": rule.condition,
            "threshold": rule.threshold,
            "metric_value": metric_value,
            "severity": rule.severity,
            "fired_at": str(trigger.fired_at),
        }

    def evaluate_all_rules(
        self, workspace_id: str
    ) -> list[dict[str, Any]]:
        """Evaluate all enabled alert rules for a workspace.

        Returns a list of triggers that fired.
        """
        rules = self.rule_repo.list(workspace_id=workspace_id)
        fired: list[dict[str, Any]] = []
        for rule in rules:
            if not rule.enabled:
                continue
            metric_value = self.metric_provider.get(rule.metric, 0.0)
            fired_condition = self._evaluate_condition(
                metric_value, rule.condition, rule.threshold
            )
            if fired_condition:
                trigger = self.trigger_repo.create(
                    rule_id=str(rule.id),
                    workspace_id=rule.workspace_id,
                    metric_value=metric_value,
                )
                fired.append(
                    {
                        "trigger_id": str(trigger.id),
                        "rule_id": str(rule.id),
                        "workspace_id": rule.workspace_id,
                        "metric": rule.metric,
                        "condition": rule.condition,
                        "threshold": rule.threshold,
                        "metric_value": metric_value,
                        "severity": rule.severity,
                        "fired_at": str(trigger.fired_at),
                    }
                )
        return fired

    def get_default_rule_configs(self) -> list[dict[str, Any]]:
        """Return the default MON-001 alert rule configurations.

        These map to the alert definitions in the slice spec:
        - High error rate (> 5% over 5 min) - critical
        - Queue backlog (> 100 jobs for 10 min) - warning
        - Failed job rate (> 10% over 15 min) - critical
        - Provider outage (unreachable 5 min) - critical
        - Disk/storage low (> 85% capacity) - warning
        - DB connection pool exhaustion (> 90% used 5 min) - critical
        """
        return [
            {
                "name": "High error rate",
                "metric": "clipyantra_errors_total",
                "condition": "gt",
                "threshold": settings.alert_error_rate_threshold_percent,
                "severity": "critical",
                "enabled": True,
            },
            {
                "name": "Queue backlog",
                "metric": "clipyantra_celery_queue_depth",
                "condition": "gt",
                "threshold": float(settings.alert_queue_backlog_threshold),
                "severity": "warning",
                "enabled": True,
            },
            {
                "name": "Failed job rate",
                "metric": "clipyantra_jobs_total",
                "condition": "gt",
                "threshold": settings.alert_failed_job_rate_threshold_percent,
                "severity": "critical",
                "enabled": True,
            },
            {
                "name": "Provider outage",
                "metric": "clipyantra_provider_reachable",
                "condition": "eq",
                "threshold": 0.0,
                "severity": "critical",
                "enabled": True,
            },
            {
                "name": "Disk/storage low",
                "metric": "clipyantra_storage_usage_bytes",
                "condition": "gt",
                "threshold": settings.alert_storage_usage_threshold_percent,
                "severity": "warning",
                "enabled": True,
            },
            {
                "name": "DB connection pool exhaustion",
                "metric": "clipyantra_db_pool_connections",
                "condition": "gt",
                "threshold": settings.alert_db_pool_exhaustion_threshold_percent,
                "severity": "critical",
                "enabled": True,
            },
        ]


__all__ = ["AlertEvaluationError", "AlertingService"]
