"""MON-001: Alert trigger repository with workspace isolation."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import AlertTrigger


class AlertTriggerRepository:
    """Repository for alert_trigger entries with workspace-scoped isolation."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    def create(
        self,
        *,
        rule_id: str,
        workspace_id: str,
        metric_value: float,
    ) -> AlertTrigger:
        with self.sessions.begin() as db:
            trigger = AlertTrigger(
                rule_id=rule_id,
                workspace_id=workspace_id,
                metric_value=metric_value,
            )
            db.add(trigger)
            db.flush()
            db.refresh(trigger)
            return trigger

    def get_by_id(self, trigger_id: str) -> AlertTrigger | None:
        with self.sessions.begin() as db:
            result = db.execute(
                select(AlertTrigger).where(AlertTrigger.id == trigger_id)
            )
            return result.scalar_one_or_none()

    def get(
        self,
        trigger_id: str,
        *,
        workspace_id: str,
    ) -> AlertTrigger | None:
        """Get a trigger by ID, enforcing workspace isolation."""
        with self.sessions.begin() as db:
            result = db.execute(
                select(AlertTrigger).where(
                    AlertTrigger.id == trigger_id,
                    AlertTrigger.workspace_id == workspace_id,
                )
            )
            return result.scalar_one_or_none()

    def list(
        self,
        *,
        workspace_id: str,
        rule_id: str | None = None,
        limit: int = 100,
    ) -> Sequence[AlertTrigger]:
        """List alert triggers for a workspace (workspace isolation enforced)."""
        with self.sessions.begin() as db:
            stmt = select(AlertTrigger).where(
                AlertTrigger.workspace_id == workspace_id
            )
            if rule_id is not None:
                stmt = stmt.where(AlertTrigger.rule_id == rule_id)
            stmt = (
                stmt.order_by(AlertTrigger.fired_at.desc())
                .limit(limit)
            )
            result = db.execute(stmt)
            return list(result.scalars().all())


__all__ = ["AlertTriggerRepository"]
