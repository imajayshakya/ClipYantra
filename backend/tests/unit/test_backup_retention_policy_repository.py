"""BKP-001 unit tests: backup retention policy repository (CRUD, workspace isolation)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import BackupRetentionPolicy, Workspace
from app.repositories.backup_retention_policy_repository import BackupRetentionPolicyRepository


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


def _make_policy(repo, workspace_id, **overrides):
    data = dict(
        id="policy-1",
        workspace_id=workspace_id,
        name="Daily Retention",
        schedule_cron="0 2 * * *",
        retention_daily_count=7,
        retention_weekly_count=4,
        retention_monthly_count=6,
        retention_max_age_days=90,
        is_active=True,
        created_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
        updated_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
    )
    data.update(overrides)
    return repo.create(**data)


class TestBackupRetentionPolicyRepository:
    def test_create_and_get(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRetentionPolicyRepository(sessions)

        policy = _make_policy(repo, workspace_id)
        assert policy.id == "policy-1"
        assert policy.workspace_id == workspace_id

        fetched = repo.get("policy-1", workspace_id=workspace_id)
        assert fetched is not None
        assert fetched.id == "policy-1"
        assert fetched.schedule_cron == "0 2 * * *"

    def test_get_workspace_isolation(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRetentionPolicyRepository(sessions)

        policy = _make_policy(repo, workspace_id)
        fetched = repo.get(policy.id, workspace_id="ws-other")
        assert fetched is None

    def test_list_filters_and_pagination(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRetentionPolicyRepository(sessions)

        _make_policy(repo, workspace_id, id="p-1", name="Daily", is_active=True)
        _make_policy(repo, workspace_id, id="p-2", name="Weekly", is_active=False)
        _make_policy(repo, workspace_id, id="p-3", name="Monthly", is_active=True)

        items = repo.list(workspace_id)
        assert len(items) == 3

        items = repo.list(workspace_id, is_active=True)
        assert len(items) == 2

        items = repo.list(workspace_id, skip=0, limit=2)
        assert len(items) == 2

    def test_count(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRetentionPolicyRepository(sessions)

        _make_policy(repo, workspace_id, id="p-1", is_active=True)
        _make_policy(repo, workspace_id, id="p-2", is_active=False)

        assert repo.count(workspace_id) == 2
        assert repo.count(workspace_id, is_active=True) == 1
        assert repo.count(workspace_id, is_active=False) == 1
        assert repo.count("ws-other") == 0

    def test_workspace_isolation_list(self, sessions):
        _seed_workspace(sessions, "ws-a")
        _seed_workspace(sessions, "ws-b")
        repo = BackupRetentionPolicyRepository(sessions)

        _make_policy(repo, "ws-a", id="p-a")
        _make_policy(repo, "ws-b", id="p-b")

        items_a = repo.list("ws-a")
        assert len(items_a) == 1
        assert items_a[0].workspace_id == "ws-a"

        items_b = repo.list("ws-b")
        assert len(items_b) == 1
        assert items_b[0].workspace_id == "ws-b"

    def test_update(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRetentionPolicyRepository(sessions)

        policy = _make_policy(repo, workspace_id)
        updated = repo.update(policy.id, workspace_id=workspace_id, is_active=False)
        assert updated is not None
        assert updated.is_active is False

        # Workspace isolation on update
        updated = repo.update(policy.id, workspace_id="ws-other", is_active=False)
        assert updated is None

    def test_delete(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRetentionPolicyRepository(sessions)

        policy = _make_policy(repo, workspace_id)
        assert repo.delete(policy.id, workspace_id=workspace_id) is True
        assert repo.get(policy.id, workspace_id=workspace_id) is None
