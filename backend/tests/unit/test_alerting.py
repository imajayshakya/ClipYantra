"""MON-001 unit tests: AlertingService threshold evaluation."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services.alerting import AlertEvaluationError, AlertingService
from app.core.config import settings as config_settings


class FakeRule:
    def __init__(self, rule_id, workspace_id, metric, condition, threshold, severity, enabled):
        self.id = rule_id
        self.workspace_id = workspace_id
        self.metric = metric
        self.condition = condition
        self.threshold = threshold
        self.severity = severity
        self.enabled = enabled


class FakeTrigger:
    def __init__(self, trigger_id, workspace_id, fired_at=None):
        self.id = trigger_id
        self.workspace_id = workspace_id
        self.fired_at = fired_at or datetime(2026, 12, 25, 10, 0, tzinfo=UTC)


class FakeRuleRepo:
    def __init__(self, rule=None):
        self.rule = rule
        self.created_triggers = []

    def get_by_id(self, rule_id):
        return self.rule

    def list(self, workspace_id=None, enabled_only=False):
        return [self.rule] if self.rule else []

    def create(self, **kwargs):
        trigger = FakeTrigger(trigger_id="trig-1", workspace_id=kwargs["workspace_id"])
        self.created_triggers.append(trigger)
        return trigger


class FakeTriggerRepo:
    def __init__(self):
        self.created = []

    def create(self, rule_id, workspace_id, metric_value):
        trigger = FakeTrigger(trigger_id="trig-1", workspace_id=workspace_id)
        self.created.append(trigger)
        return trigger


class TestAlertingService:
    def test_evaluate_condition_gt(self):
        service = AlertingService(sessions=MagicMock())
        assert service._evaluate_condition(10.0, "gt", 5.0) is True
        assert service._evaluate_condition(3.0, "gt", 5.0) is False

    def test_evaluate_condition_gte(self):
        service = AlertingService(sessions=MagicMock())
        assert service._evaluate_condition(5.0, "gte", 5.0) is True
        assert service._evaluate_condition(4.9, "gte", 5.0) is False

    def test_evaluate_condition_lt(self):
        service = AlertingService(sessions=MagicMock())
        assert service._evaluate_condition(3.0, "lt", 5.0) is True
        assert service._evaluate_condition(5.0, "lt", 5.0) is False

    def test_evaluate_condition_eq(self):
        service = AlertingService(sessions=MagicMock())
        assert service._evaluate_condition(5.0, "eq", 5.0) is True
        assert service._evaluate_condition(4.0, "eq", 5.0) is False

    def test_evaluate_condition_unknown(self):
        service = AlertingService(sessions=MagicMock())
        with pytest.raises(AlertEvaluationError):
            service._evaluate_condition(5.0, "weird", 5.0)

    @pytest.mark.asyncio
    async def test_evaluate_rule_fires(self):
        rule = FakeRule(
            rule_id="rule-1",
            workspace_id="ws-1",
            metric="errors",
            condition="gt",
            threshold=5.0,
            severity="critical",
            enabled=True,
        )
        rule_repo = FakeRuleRepo(rule=rule)
        trigger_repo = FakeTriggerRepo()
        service = AlertingService(
            sessions=MagicMock(),
            metric_provider={"errors": 10.0},
        )
        service.rule_repo = rule_repo
        service.trigger_repo = trigger_repo
        result = service.evaluate_rule(rule_id="rule-1", workspace_id="ws-1")
        assert result is not None
        assert result["rule_id"] == "rule-1"
        assert result["metric_value"] == 10.0
        assert len(trigger_repo.created) == 1

    @pytest.mark.asyncio
    async def test_evaluate_rule_not_fired(self):
        rule = FakeRule(
            rule_id="rule-1",
            workspace_id="ws-1",
            metric="errors",
            condition="gt",
            threshold=5.0,
            severity="critical",
            enabled=True,
        )
        rule_repo = FakeRuleRepo(rule=rule)
        trigger_repo = FakeTriggerRepo()
        service = AlertingService(
            sessions=MagicMock(),
            metric_provider={"errors": 2.0},
        )
        service.rule_repo = rule_repo
        service.trigger_repo = trigger_repo
        result = service.evaluate_rule(rule_id="rule-1", workspace_id="ws-1")
        assert result is None
        assert len(trigger_repo.created) == 0

    @pytest.mark.asyncio
    async def test_evaluate_rule_disabled(self):
        rule = FakeRule(
            rule_id="rule-1",
            workspace_id="ws-1",
            metric="errors",
            condition="gt",
            threshold=5.0,
            severity="critical",
            enabled=False,
        )
        rule_repo = FakeRuleRepo(rule=rule)
        trigger_repo = FakeTriggerRepo()
        service = AlertingService(
            sessions=MagicMock(),
            metric_provider={"errors": 10.0},
        )
        service.rule_repo = rule_repo
        service.trigger_repo = trigger_repo
        result = service.evaluate_rule(rule_id="rule-1", workspace_id="ws-1")
        assert result is None

    @pytest.mark.asyncio
    async def test_evaluate_rule_workspace_isolation(self):
        rule = FakeRule(
            rule_id="rule-1",
            workspace_id="ws-1",
            metric="errors",
            condition="gt",
            threshold=5.0,
            severity="critical",
            enabled=True,
        )
        rule_repo = FakeRuleRepo(rule=rule)
        trigger_repo = FakeTriggerRepo()
        service = AlertingService(
            sessions=MagicMock(),
            metric_provider={"errors": 10.0},
        )
        service.rule_repo = rule_repo
        service.trigger_repo = trigger_repo
        result = service.evaluate_rule(rule_id="rule-1", workspace_id="ws-other")
        assert result is None

    @pytest.mark.asyncio
    async def test_evaluate_rule_not_found(self):
        rule_repo = FakeRuleRepo(rule=None)
        trigger_repo = FakeTriggerRepo()
        service = AlertingService(sessions=MagicMock())
        service.rule_repo = rule_repo
        service.trigger_repo = trigger_repo
        result = service.evaluate_rule(rule_id="missing", workspace_id="ws-1")
        assert result is None

    @pytest.mark.asyncio
    async def test_evaluate_all_rules(self):
        rule = FakeRule(
            rule_id="rule-1",
            workspace_id="ws-1",
            metric="errors",
            condition="gt",
            threshold=5.0,
            severity="critical",
            enabled=True,
        )
        rule_repo = FakeRuleRepo(rule=rule)
        trigger_repo = FakeTriggerRepo()
        service = AlertingService(
            sessions=MagicMock(),
            metric_provider={"errors": 10.0},
        )
        service.rule_repo = rule_repo
        service.trigger_repo = trigger_repo
        fired = service.evaluate_all_rules(workspace_id="ws-1")
        assert len(fired) == 1
        assert fired[0]["rule_id"] == "rule-1"
        assert fired[0]["metric_value"] == 10.0

    def test_get_default_rule_configs(self):
        service = AlertingService(sessions=MagicMock())
        configs = service.get_default_rule_configs()
        names = {c["name"] for c in configs}
        expected = {
            "High error rate",
            "Queue backlog",
            "Failed job rate",
            "Provider outage",
            "Disk/storage low",
            "DB connection pool exhaustion",
        }
        assert expected.issubset(names)
        for c in configs:
            assert "metric" in c
            assert "condition" in c
            assert "threshold" in c
            assert "severity" in c
            assert "enabled" in c


__all__ = ["TestAlertingService"]


