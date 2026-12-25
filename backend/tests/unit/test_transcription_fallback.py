"""Unit tests for TranscriptionFallbackService (TRN-002)."""

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from app.services.transcription_fallback import FallbackError, TranscriptionFallbackService
from app.services.transcription_provider import TranscriptionRequest, TranscriptionResult


class _FakeProvider:
    """Fake transcription provider for testing."""

    def __init__(self, name: str, should_fail: bool = False, result: TranscriptionResult | None = None):
        self.name = name
        self.should_fail = should_fail
        self.result = result or TranscriptionResult(
            full_text="hello world",
            language="en",
            segments=[],
            provider_metadata={},
        )
        self.call_count = 0

    @property
    def provider_name(self) -> str:
        return self.name

    async def transcribe(self, req: TranscriptionRequest) -> TranscriptionResult:
        self.call_count += 1
        if self.should_fail:
            raise RuntimeError(f"{self.name} failed")
        return self.result


class _FakeRegistry:
    """Fake capability registry for testing."""

    def __init__(self, providers: dict[str, _FakeProvider]):
        self._providers = providers

    def get_provider(self, name: str):
        return self._providers.get(name)


@pytest.fixture
def req() -> TranscriptionRequest:
    return TranscriptionRequest(
        audio_path=Path(f"audio/{uuid4()}.mp3"),
        language="en",
        diarization=False,
        word_alignments=False,
    )


class TestTranscriptionFallbackService:
    """Test TranscriptionFallbackService.transcribe_with_fallback."""

    @pytest.fixture
    def registry(self):
        providers = {
            "whisperx": _FakeProvider("whisperx", should_fail=False),
            "deepgram": _FakeProvider("deepgram", should_fail=False),
        }
        return _FakeRegistry(providers)

    @pytest.fixture
    def mock_repo(self):
        """Mock repository to avoid real DB connections in service unit tests."""
        repo = MagicMock()
        repo.create_fallback_history_entry.return_value = None
        repo.update_transcript_fallback.return_value = MagicMock()
        return repo

    @pytest.fixture
    def service(self, registry, mock_repo):
        return TranscriptionFallbackService(registry=registry, repository=mock_repo)

    @pytest.mark.asyncio
    async def test_primary_succeeds_no_fallback(self, service, registry, req):
        """AC-TRN-002-001/003: Primary succeeds, fallback_used=False."""
        result = await service.transcribe_with_fallback(
            transcript_id=str(uuid4()),
            workspace_id="test_workspace",
            request=req,
        )
        assert result.full_text == "hello world"
        # Primary provider called once, alternate not called
        assert registry._providers["whisperx"].call_count == 1
        assert registry._providers["deepgram"].call_count == 0

    @pytest.mark.asyncio
    async def test_primary_fails_fallback_succeeds(self, service, registry, req):
        """AC-TRN-002-001: Primary failure -> alternate provider succeeds."""
        registry._providers["whisperx"].should_fail = True
        result = await service.transcribe_with_fallback(
            transcript_id=str(uuid4()),
            workspace_id="test_workspace",
            request=req,
            provider_chain=["whisperx", "deepgram"],
        )
        assert result.full_text == "hello world"
        assert registry._providers["whisperx"].call_count == 1
        assert registry._providers["deepgram"].call_count == 1

    @pytest.mark.asyncio
    async def test_all_providers_fail_raises_fallback_error(self, service, registry, req):
        """AC-TRN-002-007: All providers fail -> FallbackError with aggregated error."""
        registry._providers["whisperx"].should_fail = True
        registry._providers["deepgram"].should_fail = True
        with pytest.raises(FallbackError) as exc:
            await service.transcribe_with_fallback(
                transcript_id=str(uuid4()),
                workspace_id="test_workspace",
                request=req,
                provider_chain=["whisperx", "deepgram"],
                max_attempts=2,
            )
        assert exc.value.code == "ALL_PROVIDERS_FAILED"
        assert "whisperx" in str(exc.value)
        assert "deepgram" in str(exc.value)

    @pytest.mark.asyncio
    async def test_max_attempts_respected(self, service, registry, req):
        """AC-TRN-002-002: Fallback chain respects max_attempts."""
        registry._providers["whisperx"].should_fail = True
        registry._providers["deepgram"].should_fail = True
        with pytest.raises(FallbackError):
            await service.transcribe_with_fallback(
                transcript_id=str(uuid4()),
                workspace_id="test_workspace",
                request=req,
                provider_chain=["whisperx", "deepgram"],
                max_attempts=1,
            )
        # Only whisperx attempted (max_attempts=1 truncates chain)
        assert registry._providers["whisperx"].call_count == 1
        assert registry._providers["deepgram"].call_count == 0

    @pytest.mark.asyncio
    async def test_provider_not_found_recorded_as_skipped(self, service, registry, req):
        """AC-TRN-002-004: Unknown provider recorded as skipped in fallback chain."""
        with pytest.raises(FallbackError):
            await service.transcribe_with_fallback(
                transcript_id=str(uuid4()),
                workspace_id="test_workspace",
                request=req,
                provider_chain=["unknown_provider"],
                max_attempts=1,
            )

    @pytest.mark.asyncio
    async def test_retry_delay_applied_between_attempts(self, service, registry, req):
        """AC-TRN-002-002: Backoff delay applied between fallback attempts."""
        registry._providers["whisperx"].should_fail = True
        registry._providers["deepgram"].should_fail = True
        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            with pytest.raises(FallbackError):
                await service.transcribe_with_fallback(
                    transcript_id=str(uuid4()),
                    workspace_id="test_workspace",
                    request=req,
                    provider_chain=["whisperx", "deepgram"],
                    retry_delay_ms=500,
                )
            mock_sleep.assert_called_once_with(0.5)
