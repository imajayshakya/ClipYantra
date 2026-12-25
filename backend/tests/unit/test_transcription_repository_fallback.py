"""Unit tests for TranscriptionRepository fallback policy CRUD and history (TRN-002)."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import FallbackHistory, FallbackPolicy, Transcript, Workspace, new_uuid, utc_now
from app.repositories.transcription_repository import TranscriptionRepository


@pytest.fixture
def sessions():
    """Create an in-memory SQLite sessionmaker with all tables created."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    yield factory
    engine.dispose()


@pytest.fixture
def repo(sessions):
    return TranscriptionRepository(sessions)


@pytest.fixture
def workspace_id() -> str:
    return "test_workspace"


@pytest.fixture
def transcript_id() -> str:
    return str(uuid4())


from uuid import uuid4


class TestTranscriptionRepositoryFallbackPolicy:
    """Test workspace-scoped fallback policy CRUD."""

    def test_create_and_get_fallback_policy(self, repo, sessions, workspace_id):
        """Create then retrieve a fallback policy."""
        policy = repo.create_fallback_policy(
            workspace_id=workspace_id,
            enabled=True,
            provider_chain=["whisperx", "deepgram"],
            max_attempts=3,
            retry_delay_ms=1000,
        )
        assert policy.workspace_id == workspace_id
        assert policy.provider_chain == ["whisperx", "deepgram"]

        fetched = repo.get_fallback_policy(workspace_id)
        assert fetched is not None
        assert fetched.workspace_id == workspace_id
        assert fetched.provider_chain == ["whisperx", "deepgram"]

    def test_get_fallback_policy_none_when_missing(self, repo, workspace_id):
        """get_fallback_policy returns None when no policy exists."""
        assert repo.get_fallback_policy(workspace_id) is None

    def test_upsert_creates_when_missing(self, repo, sessions, workspace_id):
        """upsert_fallback_policy creates a new policy when none exists."""
        policy = repo.upsert_fallback_policy(
            workspace_id=workspace_id,
            enabled=True,
            provider_chain=["whisperx", "deepgram"],
            max_attempts=2,
            retry_delay_ms=500,
        )
        assert policy.workspace_id == workspace_id
        assert policy.max_attempts == 2

    def test_upsert_updates_when_exists(self, repo, sessions, workspace_id):
        """upsert_fallback_policy updates existing policy."""
        repo.create_fallback_policy(
            workspace_id=workspace_id,
            enabled=True,
            provider_chain=["whisperx"],
            max_attempts=1,
            retry_delay_ms=100,
        )
        policy = repo.upsert_fallback_policy(
            workspace_id=workspace_id,
            enabled=False,
            provider_chain=["deepgram"],
            max_attempts=5,
            retry_delay_ms=2000,
        )
        assert policy.enabled is False
        assert policy.provider_chain == ["deepgram"]
        assert policy.max_attempts == 5
        assert policy.retry_delay_ms == 2000

    def test_delete_fallback_policy(self, repo, sessions, workspace_id):
        """delete_fallback_policy removes the policy."""
        repo.create_fallback_policy(
            workspace_id=workspace_id,
            enabled=True,
            provider_chain=["whisperx"],
            max_attempts=1,
            retry_delay_ms=100,
        )
        assert repo.delete_fallback_policy(workspace_id) is True
        assert repo.get_fallback_policy(workspace_id) is None
        assert repo.delete_fallback_policy(workspace_id) is False

    def test_workspace_isolation(self, repo, sessions):
        """Policies are isolated per workspace."""
        repo.create_fallback_policy(
            workspace_id="ws_a",
            enabled=True,
            provider_chain=["whisperx"],
            max_attempts=1,
            retry_delay_ms=100,
        )
        repo.create_fallback_policy(
            workspace_id="ws_b",
            enabled=True,
            provider_chain=["deepgram"],
            max_attempts=2,
            retry_delay_ms=200,
        )
        assert repo.get_fallback_policy("ws_a").provider_chain == ["whisperx"]
        assert repo.get_fallback_policy("ws_b").provider_chain == ["deepgram"]

    def test_update_fallback_policy_none_when_missing(self, repo, workspace_id):
        """update_fallback_policy returns None when no policy exists."""
        result = repo.update_fallback_policy(workspace_id, enabled=False)
        assert result is None


class TestTranscriptionRepositoryFallbackHistory:
    """Test fallback history recording and retrieval."""

    def test_create_and_get_fallback_history(self, repo, sessions, transcript_id):
        """Create history entries and retrieve them ordered by attempt index."""
        repo.create_fallback_history_entry(
            transcript_id=transcript_id,
            attempt_index=0,
            provider="whisperx",
            outcome="failed",
            error_code="PROVIDER_ERROR",
            error_message="timeout",
        )
        repo.create_fallback_history_entry(
            transcript_id=transcript_id,
            attempt_index=1,
            provider="deepgram",
            outcome="succeeded",
        )

        entries = repo.get_fallback_history(transcript_id)
        assert len(entries) == 2
        assert entries[0].attempt_index == 0
        assert entries[0].provider == "whisperx"
        assert entries[0].outcome == "failed"
        assert entries[0].error_code == "PROVIDER_ERROR"
        assert entries[1].attempt_index == 1
        assert entries[1].provider == "deepgram"
        assert entries[1].outcome == "succeeded"

    def test_count_fallback_history(self, repo, sessions, transcript_id):
        """count_fallback_history returns the correct count."""
        assert repo.count_fallback_history(transcript_id) == 0
        repo.create_fallback_history_entry(
            transcript_id=transcript_id,
            attempt_index=0,
            provider="whisperx",
            outcome="failed",
        )
        repo.create_fallback_history_entry(
            transcript_id=transcript_id,
            attempt_index=1,
            provider="deepgram",
            outcome="succeeded",
        )
        assert repo.count_fallback_history(transcript_id) == 2

    def test_get_fallback_history_empty(self, repo, sessions, transcript_id):
        """get_fallback_history returns empty list when no entries."""
        assert repo.get_fallback_history(transcript_id) == []

    def test_history_ordered_by_attempt_index(self, repo, sessions, transcript_id):
        """History entries are ordered by attempt_index ascending."""
        repo.create_fallback_history_entry(
            transcript_id=transcript_id,
            attempt_index=2,
            provider="deepgram",
            outcome="succeeded",
        )
        repo.create_fallback_history_entry(
            transcript_id=transcript_id,
            attempt_index=0,
            provider="whisperx",
            outcome="failed",
        )
        repo.create_fallback_history_entry(
            transcript_id=transcript_id,
            attempt_index=1,
            provider="groq",
            outcome="failed",
        )
        entries = repo.get_fallback_history(transcript_id)
        assert [e.attempt_index for e in entries] == [0, 1, 2]
        assert [e.provider for e in entries] == ["whisperx", "groq", "deepgram"]


class TestTranscriptionRepositoryUpdateTranscriptFallback:
    """Test updating transcript fallback metadata."""

    def test_update_transcript_fallback(self, repo, sessions, transcript_id, workspace_id):
        """Update fallback metadata on a transcript."""
        # First create a transcript
        with sessions.begin() as db:
            db.add(Workspace(id=workspace_id, name="Test Workspace"))
            db.flush()
            db.add(
                Transcript(
                    id=transcript_id,
                    source_id=str(uuid4()),
                    media_asset_id=str(uuid4()),
                    workspace_id=workspace_id,
                    provider="whisperx",
                    model="large-v3",
                    language="en",
                    full_text="",
                    status="queued",
                )
            )

        updated = repo.update_transcript_fallback(
            transcript_id=transcript_id,
            workspace_id=workspace_id,
            fallback_used=True,
            fallback_provider="deepgram",
            primary_provider="whisperx",
            fallback_chain=[{"attempt_index": 0, "provider": "whisperx", "outcome": "failed"}],
            status="completed",
        )
        assert updated is not None
        assert updated.fallback_used is True
        assert updated.fallback_provider == "deepgram"
        assert updated.primary_provider == "whisperx"
        assert updated.status == "completed"

    def test_update_transcript_fallback_none_when_missing(self, repo, workspace_id):
        """update_transcript_fallback returns None for missing transcript."""
        result = repo.update_transcript_fallback(
            transcript_id="nonexistent",
            workspace_id=workspace_id,
            fallback_used=True,
        )
        assert result is None
