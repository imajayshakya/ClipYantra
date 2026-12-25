"""SEC-001 unit tests: security audit repository (CRUD, workspace isolation)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import SecurityAuditLog, Workspace
from app.repositories.security_audit_repository import SecurityAuditRepository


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


def _make_entry(repo, workspace_id, **overrides):
    data = dict(
        workspace_id=workspace_id,
        actor_user_id="user-1",
        event_type="auth_failure",
        severity="warning",
        ip_address="10.0.0.1",
        user_agent="Mozilla/5.0",
        endpoint="/auth/login",
        details={"attempt": 1},
        created_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
    )
    data.update(overrides)
    return repo.create(**data)


class TestSecurityAuditRepository:
    def test_create_and_get(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = SecurityAuditRepository(sessions)

        entry = _make_entry(repo, workspace_id)
        assert entry.id is not None
        assert entry.workspace_id == workspace_id

        fetched = repo.get(entry.id, workspace_id=workspace_id)
        assert fetched is not None
        assert fetched.id == entry.id
        assert fetched.event_type == "auth_failure"

    def test_get_workspace_isolation(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = SecurityAuditRepository(sessions)

        entry = _make_entry(repo, workspace_id)
        fetched = repo.get(entry.id, workspace_id="ws-other")
        assert fetched is None

    def test_list_filters_and_pagination(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = SecurityAuditRepository(sessions)

        _make_entry(repo, workspace_id, event_type="auth_failure", severity="warning")
        _make_entry(repo, workspace_id, event_type="rate_limit_hit", severity="warning")
        _make_entry(repo, workspace_id, event_type="suspicious_activity", severity="error")

        items = repo.list(workspace_id)
        assert len(items) == 3

        items = repo.list(workspace_id, event_type="auth_failure")
        assert len(items) == 1
        assert items[0].event_type == "auth_failure"

        items = repo.list(workspace_id, severity="warning")
        assert len(items) == 2

        items = repo.list(workspace_id, skip=0, limit=2)
        assert len(items) == 2

    def test_count(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = SecurityAuditRepository(sessions)

        _make_entry(repo, workspace_id, event_type="auth_failure", severity="warning")
        _make_entry(repo, workspace_id, event_type="rate_limit_hit", severity="warning")
        _make_entry(repo, workspace_id, event_type="suspicious_activity", severity="error")

        assert repo.count(workspace_id) == 3
        assert repo.count(workspace_id, event_type="auth_failure") == 1
        assert repo.count(workspace_id, severity="error") == 1
        assert repo.count("ws-other") == 0

    def test_workspace_isolation_list(self, sessions):
        _seed_workspace(sessions, "ws-a")
        _seed_workspace(sessions, "ws-b")
        repo = SecurityAuditRepository(sessions)

        _make_entry(repo, "ws-a", event_type="auth_failure")
        _make_entry(repo, "ws-b", event_type="rate_limit_hit")

        items_a = repo.list("ws-a")
        assert len(items_a) == 1
        assert items_a[0].workspace_id == "ws-a"

        items_b = repo.list("ws-b")
        assert len(items_b) == 1
        assert items_b[0].workspace_id == "ws-b"
