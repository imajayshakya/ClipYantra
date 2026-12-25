"""BKP-001 unit tests: backup repository (CRUD, workspace isolation)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import Backup, Workspace
from app.repositories.backup_repository import BackupRepository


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


def _make_backup(repo, workspace_id, **overrides):
    data = dict(
        id="backup-1",
        workspace_id=workspace_id,
        backup_type="full",
        status="pending",
        started_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
        completed_at=None,
        file_path=None,
        file_size_bytes=None,
        checksum=None,
        retention_policy_id=None,
        error_message=None,
        verified_at=None,
        verification_result=None,
        created_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
        updated_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
    )
    data.update(overrides)
    return repo.create(**data)


class TestBackupRepository:
    def test_create_and_get(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRepository(sessions)

        backup = _make_backup(repo, workspace_id)
        assert backup.id == "backup-1"
        assert backup.workspace_id == workspace_id

        fetched = repo.get("backup-1", workspace_id=workspace_id)
        assert fetched is not None
        assert fetched.id == "backup-1"
        assert fetched.backup_type == "full"

    def test_get_workspace_isolation(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRepository(sessions)

        backup = _make_backup(repo, workspace_id)
        fetched = repo.get(backup.id, workspace_id="ws-other")
        assert fetched is None

    def test_list_filters_and_pagination(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRepository(sessions)

        _make_backup(repo, workspace_id, id="b-1", backup_type="full", status="success")
        _make_backup(repo, workspace_id, id="b-2", backup_type="db_only", status="running")
        _make_backup(repo, workspace_id, id="b-3", backup_type="full", status="failed")

        items = repo.list(workspace_id)
        assert len(items) == 3

        items = repo.list(workspace_id, backup_type="full")
        assert len(items) == 2

        items = repo.list(workspace_id, status="failed")
        assert len(items) == 1
        assert items[0].status == "failed"

        items = repo.list(workspace_id, skip=0, limit=2)
        assert len(items) == 2

    def test_count(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRepository(sessions)

        _make_backup(repo, workspace_id, id="b-1", status="success")
        _make_backup(repo, workspace_id, id="b-2", status="running")
        _make_backup(repo, workspace_id, id="b-3", status="failed")

        assert repo.count(workspace_id) == 3
        assert repo.count(workspace_id, status="failed") == 1
        assert repo.count(workspace_id, status="running") == 1
        assert repo.count("ws-other") == 0

    def test_workspace_isolation_list(self, sessions):
        _seed_workspace(sessions, "ws-a")
        _seed_workspace(sessions, "ws-b")
        repo = BackupRepository(sessions)

        _make_backup(repo, "ws-a", id="b-a", status="success")
        _make_backup(repo, "ws-b", id="b-b", status="failed")

        items_a = repo.list("ws-a")
        assert len(items_a) == 1
        assert items_a[0].workspace_id == "ws-a"

        items_b = repo.list("ws-b")
        assert len(items_b) == 1
        assert items_b[0].workspace_id == "ws-b"

    def test_update(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRepository(sessions)

        backup = _make_backup(repo, workspace_id)
        updated = repo.update(backup.id, workspace_id=workspace_id, status="success", checksum="abc123")
        assert updated is not None
        assert updated.status == "success"
        assert updated.checksum == "abc123"

        # Workspace isolation on update
        updated = repo.update(backup.id, workspace_id="ws-other", status="failed")
        assert updated is None

    def test_delete(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRepository(sessions)

        backup = _make_backup(repo, workspace_id)
        assert repo.delete(backup.id, workspace_id=workspace_id) is True
        assert repo.get(backup.id, workspace_id=workspace_id) is None

        # Workspace isolation on delete
        backup2 = _make_backup(repo, workspace_id, id="b-keep")
        assert repo.delete(backup2.id, workspace_id="ws-other") is False
        assert repo.get(backup2.id, workspace_id=workspace_id) is not None

    def test_get_latest_successful(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRepository(sessions)

        _make_backup(repo, workspace_id, id="b-1", status="failed", created_at=datetime(2026, 12, 25, 9, 0, tzinfo=UTC), completed_at=datetime(2026, 12, 25, 9, 30, tzinfo=UTC))
        _make_backup(repo, workspace_id, id="b-2", status="success", created_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC), completed_at=datetime(2026, 12, 25, 10, 30, tzinfo=UTC))
        _make_backup(repo, workspace_id, id="b-3", status="success", created_at=datetime(2026, 12, 25, 11, 0, tzinfo=UTC), completed_at=datetime(2026, 12, 25, 11, 30, tzinfo=UTC))

        latest = repo.get_latest_successful(workspace_id)
        assert latest is not None
        assert latest.id == "b-3"

        # No successful backups in another workspace
        ws2 = _seed_workspace(sessions, "ws-2")
        _make_backup(repo, ws2, id="b-4", status="failed")
        assert repo.get_latest_successful(ws2) is None

    def test_count_failures_since(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRepository(sessions)

        _make_backup(repo, workspace_id, id="b-1", status="failed", created_at=datetime(2026, 12, 24, 10, 0, tzinfo=UTC))
        _make_backup(repo, workspace_id, id="b-2", status="failed", created_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC))

        since = datetime(2026, 12, 25, 0, 0, tzinfo=UTC)
        assert repo.count_failures_since(workspace_id, since) == 1

    def test_get_expired_backups(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRepository(sessions)

        # Create several successful backups on different dates
        base = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
        for i in range(10):
            _make_backup(
                repo,
                workspace_id,
                id=f"b-{i}",
                status="success",
                created_at=base.replace(day=20 + i),
            )

        prunable = repo.get_expired_backups(
            max_age_days=5,
            daily_count=2,
            weekly_count=1,
            monthly_count=1,
        )
        # Some backups older than max_age_days should be prunable
        assert len(prunable) > 0
