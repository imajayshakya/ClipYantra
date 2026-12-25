"""MON-001 unit tests: alert rule repository (CRUD, workspace isolation)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import AlertRule, Workspace
from app.repositories.alert_rule_repository import AlertRuleRepository


@pytest.fixture
def sessions():
    engine = create_engine(
        "sqlite:///:memory:",
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(
        bind=engine,
        class_=Session,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )
    return factory


def _seed_workspace(sessions, workspace_id="ws-1"):
    with sessions.begin() as db:
        db.add(Workspace(id=workspace_id, name="Test Workspace"))
    return workspace_id


def _make_rule(repo, workspace_id, **overrides):
    data = dict(
        workspace_id=workspace_id,
        name="High error rate",
        metric="clipyantra_errors_total",
        condition="gt",
        threshold=5.0,
        severity="critical",
        enabled=True,
        notification_channels=None,
    )
    data.update(overrides)
    return repo.create(**data)


class TestAlertRuleRepository:
    def test_create_and_get(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = AlertRuleRepository(sessions)

        rule = _make_rule(repo, workspace_id)
        assert rule.id is not None
        assert rule.workspace_id == workspace_id

        fetched = repo.get_by_id(rule.id)
        assert fetched is not None
        assert fetched.id == rule.id
        assert fetched.name == "High error rate"

    def test_get_workspace_isolation(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = AlertRuleRepository(sessions)

        rule = _make_rule(repo, workspace_id)
        fetched = repo.get(rule.id, workspace_id="ws-other")
        assert fetched is None

    def test_list_filters_and_pagination(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = AlertRuleRepository(sessions)

        _make_rule(repo, workspace_id, metric="errors", condition="gt", threshold=5.0)
        _make_rule(repo, workspace_id, metric="queue", condition="gt", threshold=100.0)

        items = repo.list(workspace_id=workspace_id)
        assert len(items) == 2

        items = repo.list(workspace_id=workspace_id, enabled_only=True)
        assert len(items) == 2

    def test_list_workspace_isolation(self, sessions):
        _seed_workspace(sessions, "ws-a")
        _seed_workspace(sessions, "ws-b")
        repo = AlertRuleRepository(sessions)

        _make_rule(repo, "ws-a", name="Rule A")
        _make_rule(repo, "ws-b", name="Rule B")

        items_a = repo.list(workspace_id="ws-a")
        assert len(items_a) == 1
        assert items_a[0].workspace_id == "ws-a"

        items_b = repo.list(workspace_id="ws-b")
        assert len(items_b) == 1
        assert items_b[0].workspace_id == "ws-b"

    def test_update(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = AlertRuleRepository(sessions)

        rule = _make_rule(repo, workspace_id, name="Old Name")
        updated = repo.update(
            rule_id=rule.id,
            workspace_id=workspace_id,
            updates={"name": "New Name", "threshold": 10.0},
        )
        assert updated is not None
        assert updated.name == "New Name"
        assert updated.threshold == 10.0

    def test_update_workspace_isolation(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = AlertRuleRepository(sessions)

        rule = _make_rule(repo, workspace_id, name="Old Name")
        updated = repo.update(
            rule_id=rule.id,
            workspace_id="ws-other",
            updates={"name": "New Name"},
        )
        assert updated is None

    def test_delete(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = AlertRuleRepository(sessions)

        rule = _make_rule(repo, workspace_id)
        deleted = repo.delete(rule_id=rule.id, workspace_id=workspace_id)
        assert deleted is True
        assert repo.get_by_id(rule.id) is None

    def test_delete_workspace_isolation(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = AlertRuleRepository(sessions)

        rule = _make_rule(repo, workspace_id)
        deleted = repo.delete(rule_id=rule.id, workspace_id="ws-other")
        assert deleted is False


__all__ = ["TestAlertRuleRepository"]
