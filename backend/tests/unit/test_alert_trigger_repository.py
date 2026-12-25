"""MON-001 unit tests: alert trigger repository (CRUD, workspace isolation)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import AlertTrigger, Workspace
from app.repositories.alert_trigger_repository import AlertTriggerRepository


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


def _make_trigger(repo, workspace_id, **overrides):
    data = dict(
        rule_id="rule-1",
        workspace_id=workspace_id,
        metric_value=12.5,
    )
    data.update(overrides)
    return repo.create(**data)


class TestAlertTriggerRepository:
    def test_create_and_get(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = AlertTriggerRepository(sessions)

        trigger = _make_trigger(repo, workspace_id)
        assert trigger.id is not None
        assert trigger.workspace_id == workspace_id
        assert trigger.metric_value == 12.5

        fetched = repo.get_by_id(trigger.id)
        assert fetched is not None
        assert fetched.id == trigger.id

    def test_get_workspace_isolation(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = AlertTriggerRepository(sessions)

        trigger = _make_trigger(repo, workspace_id)
        fetched = repo.get(trigger.id, workspace_id="ws-other")
        assert fetched is None

    def test_list_filters_and_limit(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = AlertTriggerRepository(sessions)

        _make_trigger(repo, workspace_id, rule_id="rule-1", metric_value=1.0)
        _make_trigger(repo, workspace_id, rule_id="rule-2", metric_value=2.0)
        _make_trigger(repo, workspace_id, rule_id="rule-1", metric_value=3.0)

        items = repo.list(workspace_id=workspace_id)
        assert len(items) == 3

        items = repo.list(workspace_id=workspace_id, rule_id="rule-1")
        assert len(items) == 2
        assert all(i.rule_id == "rule-1" for i in items)

        items = repo.list(workspace_id=workspace_id, limit=1)
        assert len(items) == 1

    def test_list_workspace_isolation(self, sessions):
        _seed_workspace(sessions, "ws-a")
        _seed_workspace(sessions, "ws-b")
        repo = AlertTriggerRepository(sessions)

        _make_trigger(repo, "ws-a", metric_value=1.0)
        _make_trigger(repo, "ws-b", metric_value=2.0)

        items_a = repo.list(workspace_id="ws-a")
        assert len(items_a) == 1
        assert items_a[0].workspace_id == "ws-a"

        items_b = repo.list(workspace_id="ws-b")
        assert len(items_b) == 1
        assert items_b[0].workspace_id == "ws-b"


__all__ = ["TestAlertTriggerRepository"]
