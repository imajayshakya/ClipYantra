"""TRN-002 Transcription Fallback Service.

Fallback orchestration: primary provider attempt -> error detection ->
alternate provider selection -> retry with backoff.

Records fallback chain (ordered list of attempted providers with outcomes)
on the Transcript model and per-attempt entries in FallbackHistory.
"""

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

from app.db.models import FallbackHistory, Transcript, new_uuid, utc_now
from app.db.session import get_sync_session_factory
from app.repositories.transcription_repository import TranscriptionRepository
from app.services.capability_registry import CapabilityRegistry
from app.services.transcription_provider import (
    TranscriptionProvider,
    TranscriptionRequest,
    TranscriptionResult,
)

logger = logging.getLogger(__name__)


class FallbackError(Exception):
    """Raised when all fallback providers are exhausted."""

    def __init__(
        self,
        message: str,
        code: str = "ALL_PROVIDERS_FAILED",
        fallback_chain: list[dict] | None = None,
        primary_error: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.fallback_chain = fallback_chain or []
        self.primary_error = primary_error


class TranscriptionFallbackService:
    """Orchestrates transcription with provider fallback."""

    def __init__(
        self,
        registry: CapabilityRegistry,
        repository: TranscriptionRepository | None = None,
    ) -> None:
        self.registry = registry
        self.repository = repository or TranscriptionRepository(
            get_sync_session_factory()
        )

    # --- Public API ---

    async def transcribe_with_fallback(
        self,
        *,
        transcript_id: str,
        workspace_id: str,
        request: TranscriptionRequest,
        provider_chain: list[str] | None = None,
        max_attempts: int = 3,
        retry_delay_ms: int = 1000,
    ) -> TranscriptionResult:
        """
        Transcribe audio with automatic provider fallback.

        Attempts providers in order. On provider failure, retries with the
        next provider in the chain until one succeeds or all are exhausted.

        Returns the successful TranscriptionResult.
        Raises FallbackError if all providers fail.
        """
        chain = provider_chain or ["whisperx", "deepgram"]
        chain = chain[:max_attempts]

        fallback_chain_records: list[dict[str, Any]] = []
        primary_provider: str | None = None
        last_error: Exception | None = None
        result: TranscriptionResult | None = None
        succeeded_provider: str | None = None

        for attempt_index, provider_name in enumerate(chain):
            provider = self.registry.get_provider(provider_name)
            if provider is None:
                record = {
                    "attempt_index": attempt_index,
                    "provider": provider_name,
                    "error_code": "PROVIDER_NOT_FOUND",
                    "timestamp": utc_now().isoformat(),
                    "outcome": "skipped",
                    "error_message": f"Provider '{provider_name}' not available",
                }
                fallback_chain_records.append(record)
                self._record_history_entry(
                    transcript_id=transcript_id,
                    attempt_index=attempt_index,
                    provider=provider_name,
                    outcome="skipped",
                    error_code="PROVIDER_NOT_FOUND",
                    error_message=record["error_message"],
                )
                continue

            if primary_provider is None:
                primary_provider = provider_name

            try:
                result = await provider.transcribe(request)
                succeeded_provider = provider_name
                record = {
                    "attempt_index": attempt_index,
                    "provider": provider_name,
                    "error_code": None,
                    "timestamp": utc_now().isoformat(),
                    "outcome": "succeeded",
                    "error_message": None,
                }
                fallback_chain_records.append(record)
                self._record_history_entry(
                    transcript_id=transcript_id,
                    attempt_index=attempt_index,
                    provider=provider_name,
                    outcome="succeeded",
                )
                break  # Success — stop trying remaining providers

            except Exception as exc:  # noqa: BLE001 — capture any provider error
                last_error = exc
                error_code = getattr(exc, "code", "PROVIDER_ERROR")
                error_message = str(exc)
                record = {
                    "attempt_index": attempt_index,
                    "provider": provider_name,
                    "error_code": error_code,
                    "timestamp": utc_now().isoformat(),
                    "outcome": "failed",
                    "error_message": error_message,
                }
                fallback_chain_records.append(record)
                self._record_history_entry(
                    transcript_id=transcript_id,
                    attempt_index=attempt_index,
                    provider=provider_name,
                    outcome="failed",
                    error_code=error_code,
                    error_message=error_message,
                )

                # Backoff before next attempt (except after the last one)
                if attempt_index < len(chain) - 1:
                    await asyncio.sleep(retry_delay_ms / 1000.0)

        # Persist fallback metadata on the transcript
        self._persist_transcript_fallback(
            transcript_id=transcript_id,
            workspace_id=workspace_id,
            primary_provider=primary_provider,
            fallback_used=succeeded_provider is not None and primary_provider != succeeded_provider,
            fallback_provider=succeeded_provider if succeeded_provider != primary_provider else None,
            fallback_chain=fallback_chain_records,
            status="succeeded" if result is not None else "failed",
        )

        if result is not None:
            return result

        # All providers failed — raise aggregated error
        aggregated_error = "; ".join(
            f"{r['provider']}:{r.get('error_code') or 'unknown'}" for r in fallback_chain_records
        )
        raise FallbackError(
            message=f"All transcription providers failed: {aggregated_error}",
            code="ALL_PROVIDERS_FAILED",
            fallback_chain=fallback_chain_records,
            primary_error=str(last_error) if last_error else None,
        )

    # --- Internal helpers ---

    def _record_history_entry(
        self,
        *,
        transcript_id: str,
        attempt_index: int,
        provider: str,
        outcome: str,
        error_code: str | None = None,
        error_message: str | None = None,
        timestamp: datetime | None = None,
    ) -> None:
        """Record a fallback attempt history entry (sync DB, fire-and-forget safe)."""
        try:
            self.repository.create_fallback_history_entry(
                transcript_id=transcript_id,
                attempt_index=attempt_index,
                provider=provider,
                outcome=outcome,
                error_code=error_code,
                error_message=error_message,
                timestamp=timestamp,
            )
        except Exception:  # noqa: BLE001 — history recording must not break transcription
            logger.exception("Failed to record fallback history entry")

    def _persist_transcript_fallback(
        self,
        *,
        transcript_id: str,
        workspace_id: str,
        primary_provider: str | None,
        fallback_used: bool,
        fallback_provider: str | None,
        fallback_chain: list[dict[str, Any]],
        status: str,
    ) -> None:
        """Persist fallback metadata on the Transcript record."""
        try:
            self.repository.update_transcript_fallback(
                transcript_id=transcript_id,
                workspace_id=workspace_id,
                fallback_used=fallback_used,
                fallback_provider=fallback_provider,
                primary_provider=primary_provider,
                fallback_chain=fallback_chain,
                status=status,
            )
        except Exception:  # noqa: BLE001 — metadata persistence must not break transcription
            logger.exception("Failed to persist transcript fallback metadata")
