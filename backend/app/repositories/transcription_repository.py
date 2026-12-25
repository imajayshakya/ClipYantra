"""TRN-002 Transcription Fallback Repository.

Repository for fallback policy CRUD (workspace-scoped) and fallback history recording.
All queries are scoped by workspace_id for tenant isolation.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import FallbackHistory, FallbackPolicy, Transcript


class TranscriptionRepository:
    """Repository for transcription fallback policy and fallback history."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    # --- Fallback Policy (workspace-scoped) ---

    def get_fallback_policy(
        self, workspace_id: str
    ) -> FallbackPolicy | None:
        """Get the fallback policy for a workspace."""
        with self.sessions.begin() as db:
            query = select(FallbackPolicy).where(
                FallbackPolicy.workspace_id == workspace_id
            )
            return db.execute(query).scalar_one_or_none()

    def create_fallback_policy(
        self, workspace_id: str, **kwargs: Any
    ) -> FallbackPolicy:
        """Create a fallback policy for a workspace."""
        with self.sessions.begin() as db:
            instance = FallbackPolicy(
                workspace_id=workspace_id, **kwargs
            )
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def update_fallback_policy(
        self,
        workspace_id: str,
        **kwargs: Any,
    ) -> FallbackPolicy | None:
        """Update a workspace's fallback policy."""
        with self.sessions.begin() as db:
            query = select(FallbackPolicy).where(
                FallbackPolicy.workspace_id == workspace_id
            )
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return None
            for key, value in kwargs.items():
                setattr(instance, key, value)
            db.flush()
            db.refresh(instance)
            return instance

    def upsert_fallback_policy(
        self,
        workspace_id: str,
        enabled: bool,
        provider_chain: list[str],
        max_attempts: int,
        retry_delay_ms: int,
    ) -> FallbackPolicy:
        """Create or update (upsert) a workspace fallback policy."""
        existing = self.get_fallback_policy(workspace_id)
        if existing is not None:
            return self.update_fallback_policy(
                workspace_id,
                enabled=enabled,
                provider_chain=provider_chain,
                max_attempts=max_attempts,
                retry_delay_ms=retry_delay_ms,
            )
        return self.create_fallback_policy(
            workspace_id,
            enabled=enabled,
            provider_chain=provider_chain,
            max_attempts=max_attempts,
            retry_delay_ms=retry_delay_ms,
        )

    def delete_fallback_policy(
        self, workspace_id: str
    ) -> bool:
        """Delete a workspace's fallback policy."""
        with self.sessions.begin() as db:
            query = select(FallbackPolicy).where(
                FallbackPolicy.workspace_id == workspace_id
            )
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return False
            db.delete(instance)
            db.flush()
            return True

    # --- Fallback History ---

    def create_fallback_history_entry(
        self,
        transcript_id: str,
        attempt_index: int,
        provider: str,
        outcome: str,
        *,
        error_code: str | None = None,
        error_message: str | None = None,
        timestamp: datetime | None = None,
    ) -> FallbackHistory:
        """Record a single fallback attempt in history."""
        with self.sessions.begin() as db:
            instance = FallbackHistory(
                transcript_id=transcript_id,
                attempt_index=attempt_index,
                provider=provider,
                outcome=outcome,
                error_code=error_code,
                error_message=error_message,
                timestamp=timestamp or datetime.now(tz=None),
            )
            db.add(instance)
            db.flush()
            db.refresh(instance)
            return instance

    def get_fallback_history(
        self,
        transcript_id: str,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[FallbackHistory]:
        """List fallback history entries for a transcript, ordered by attempt index."""
        with self.sessions.begin() as db:
            query = (
                select(FallbackHistory)
                .where(FallbackHistory.transcript_id == transcript_id)
                .order_by(FallbackHistory.attempt_index.asc())
                .offset(skip)
                .limit(limit)
            )
            result = db.execute(query)
            return list(result.scalars().all())

    def count_fallback_history(
        self, transcript_id: str
    ) -> int:
        """Count fallback history entries for a transcript."""
        with self.sessions.begin() as db:
            query = select(func.count(FallbackHistory.id)).where(
                FallbackHistory.transcript_id == transcript_id
            )
            return db.execute(query).scalar_one()

    # --- Transcript fallback metadata ---

    def update_transcript_fallback(
        self,
        transcript_id: str,
        *,
        workspace_id: str,
        fallback_used: bool | None = None,
        fallback_provider: str | None = None,
        primary_provider: str | None = None,
        fallback_chain: list[dict] | None = None,
        status: str | None = None,
    ) -> Transcript | None:
        """Update fallback metadata on a transcript (workspace-scoped)."""
        with self.sessions.begin() as db:
            query = select(Transcript).where(Transcript.id == transcript_id)
            if workspace_id is not None:
                query = query.where(Transcript.workspace_id == workspace_id)
            instance = db.execute(query).scalar_one_or_none()
            if instance is None:
                return None
            if fallback_used is not None:
                instance.fallback_used = fallback_used
            if fallback_provider is not None:
                instance.fallback_provider = fallback_provider
            if primary_provider is not None:
                instance.primary_provider = primary_provider
            if fallback_chain is not None:
                instance.fallback_chain = fallback_chain
            if status is not None:
                instance.status = status
            db.flush()
            db.refresh(instance)
            return instance
