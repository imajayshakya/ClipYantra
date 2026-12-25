"""BKP-001 unit tests: backup restore verification repository (CRD, workspace isolation)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import Backup, BackupRestoreVerification, Workspace
from app.repositories.backup_restore_verification_repository import (
    BackupRestoreVerificationRepository,
)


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


def _seed_workspace(sessions, workspace_id="ws-1", backup_id="backup-1"):
    with sessions.begin() as db:
        db.add(Workspace(id=workspace_id, name="Test Workspace"))
        db.add(Backup(
            id=backup_id,
            workspace_id=workspace_id,
            backup_type="full",
            status="success",
            created_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
            updated_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
        ))
    return workspace_id


def _make_verification(repo, workspace_id, **overrides):
    data = dict(
        id="verification-1",
        backup_id="backup-1",
        workspace_id=workspace_id,
        status="pending",
        verified_at=None,
        error_message=None,
        created_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
        updated_at=datetime(2026, 12, 25, 10, 0, tzinfo=UTC),
    )
    data.update(overrides)
    return repo.create(**data)


class TestBackupRestoreVerificationRepository:
    def test_create_and_get(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRestoreVerificationRepository(sessions)

        verification = _make_verification(repo, workspace_id)
        assert verification.id == "verification-1"
        assert verification.backup_id == "backup-1"
        assert verification.workspace_id == workspace_id

        fetched = repo.get("verification-1", workspace_id=workspace_id)
        assert fetched is not None
        assert fetched.id == "verification-1"
        assert fetched.status == "pending"

    def test_get_workspace_isolation(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRestoreVerificationRepository(sessions)

        verification = _make_verification(repo, workspace_id)
        fetched = repo.get(verification.id, workspace_id="ws-other")
        assert fetched is None

    def test_list_filters_and_pagination(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRestoreVerificationRepository(sessions)

        _make_verification(repo, workspace_id, id="v-1", status="passed")
        _make_verification(repo, workspace_id, id="v-2", status="failed")
        _make_verification(repo, workspace_id, id="v-3", status="passed")

        items = repo.list(workspace_id)
        assert len(items) == 3

        items = repo.list(workspace_id, status="passed")
        assert len(items) == 2

        items = repo.list(workspace_id, skip=0, limit=2)
        assert len(items) == 2

    def test_count(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRestoreVerificationRepository(sessions)

        _make_verification(repo, workspace_id, id="v-1", status="passed")
        _make_verification(repo, workspace_id, id="v-2", status="failed")

        assert repo.count(workspace_id) == 2
        assert repo.count(workspace_id, status="passed") == 1
        assert repo.count(workspace_id, status="failed") == 1
        assert repo.count("ws-other") == 0

    def test_workspace_isolation_list(self, sessions):
        _seed_workspace(sessions, "ws-a", backup_id="backup-a")
        _seed_workspace(sessions, "ws-b", backup_id="backup-b")
        repo = BackupRestoreVerificationRepository(sessions)

        _make_verification(repo, "ws-a", id="v-a", backup_id="backup-a")
        _make_verification(repo, "ws-b", id="v-b", backup_id="backup-b")

        items_a = repo.list("ws-a")
        assert len(items_a) == 1
        assert items_a[0].workspace_id == "ws-a"

        items_b = repo.list("ws-b")
        assert len(items_b) == 1
        assert items_b[0].workspace_id == "ws-b"

    def test_get_latest_by_backup(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRestoreVerificationRepository(sessions)

        _make_verification(repo, workspace_id, id="v-1", created_at=datetime(2026, 12, 25, 9, 0, tzinfo=UTC))
        _make_verification(repo, workspace_id, id="v-2", created_at=datetime(2026, 12, 25, 11, 0, tzinfo=UTC))

        latest = repo.get_latest_by_backup("backup-1", workspace_id=workspace_id)
        assert latest is not None
        assert latest.id == "v-2"

        # No verifications for a different backup
        latest = repo.get_latest_by_backup("backup-999", workspace_id=workspace_id)
        assert latest is None

    def test_update(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRestoreVerificationRepository(sessions)

        verification = _make_verification(repo, workspace_id)
        updated = repo.update(verification.id, workspace_id=workspace_id, status="passed")
        assert updated is not None
        assert updated.status == "passed"

        # Workspace isolation on update
        updated = repo.update(verification.id, workspace_id="ws-other", status="failed")
        assert updated is None

    def test_delete(self, sessions):
        workspace_id = _seed_workspace(sessions)
        repo = BackupRestoreVerificationRepository(sessions)

        verification = _make_verification(repo, workspace_id)
        assert repo.delete(verification.id, workspace_id=workspace_id) is True
        assert repo.get(verification.id, workspace_id=workspace_id) is None
