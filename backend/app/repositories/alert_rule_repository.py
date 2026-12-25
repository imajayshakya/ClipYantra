"""MON-001: Alert rule repository with workspace isolation."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import AlertRule


class AlertRuleRepository:
    """Repository for alert_rule entries with workspace-scoped isolation."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    def create(
        self,
        *,
        workspace_id: str,
        name: str,
        description: str | None = None,
        metric: str,
        condition: str,
        threshold: float,
        severity: str = "warning",
        enabled: bool = True,
        notification_channels: str | None = None,
    ) -> AlertRule:
        with self.sessions.begin() as db:
            rule = AlertRule(
                workspace_id=workspace_id,
                name=name,
                description=description,
                metric=metric,
                condition=condition,
                threshold=threshold,
                severity=severity,
                enabled=enabled,
                notification_channels=notification_channels,
            )
            db.add(rule)
            db.flush()
            db.refresh(rule)
            return rule

    def get_by_id(self, rule_id: str) -> AlertRule | None:
        with self.sessions.begin() as db:
            result = db.execute(select(AlertRule).where(AlertRule.id == rule_id))
            return result.scalar_one_or_none()

    def get(
        self,
        rule_id: str,
        *,
        workspace_id: str,
    ) -> AlertRule | None:
        """Get a rule by ID, enforcing workspace isolation."""
        with self.sessions.begin() as db:
            result = db.execute(
                select(AlertRule).where(
                    AlertRule.id == rule_id,
                    AlertRule.workspace_id == workspace_id,
                )
            )
            return result.scalar_one_or_none()

    def list(
        self,
        *,
        workspace_id: str,
        enabled_only: bool = False,
    ) -> Sequence[AlertRule]:
        """List alert rules for a workspace (workspace isolation enforced)."""
        with self.sessions.begin() as db:
            stmt = select(AlertRule).where(AlertRule.workspace_id == workspace_id)
            if enabled_only:
                stmt = stmt.where(AlertRule.enabled == True)  # noqa: E712
            stmt = stmt.order_by(AlertRule.created_at.desc())
            result = db.execute(stmt)
            return list(result.scalars().all())

    def update(
        self,
        *,
        rule_id: str,
        workspace_id: str,
        updates: dict[str, Any],
    ) -> AlertRule | None:
        with self.sessions.begin() as db:
            result = db.execute(
                select(AlertRule).where(
                    AlertRule.id == rule_id,
                    AlertRule.workspace_id == workspace_id,
                )
            )
            rule = result.scalar_one_or_none()
            if rule is None:
                return None
            for key, value in updates.items():
                if hasattr(rule, key):
                    setattr(rule, key, value)
            rule.updated_at = datetime.now(UTC)
            db.flush()
            return rule

    def delete(self, *, rule_id: str, workspace_id: str) -> bool:
        with self.sessions.begin() as db:
            result = db.execute(
                select(AlertRule).where(
                    AlertRule.id == rule_id,
                    AlertRule.workspace_id == workspace_id,
                )
            )
            rule = result.scalar_one_or_none()
            if rule is None:
                return False
            db.delete(rule)
            db.flush()
            return True


__all__ = ["AlertRuleRepository"]
