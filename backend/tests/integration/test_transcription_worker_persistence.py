"""Real-worker integration tests for DEF-ING-003-001; providers and audio are deterministic."""

import json
from hashlib import sha256
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.job_repository import transcription_retry_identity
from app.db.models import (
    MediaAsset,
    OutboxEvent,
    ProcessingJob,
    SourceRecord,
    SourceRights,
    Transcript,
    TranscriptSegment,
    User,
    Workspace,
    WorkspaceMember,
)
from app.services.auth import hash_password
from app.services.audio_extractor import AudioChunk, ExtractionResult
from app.services.transcription_job import MAX_ATTEMPTS, RetryAnalysis, _consume
from app.services.transcription_provider import SegmentResult, TranscriptionResult, WordAlignment


@pytest.fixture
def media_asset_id(sessions: sessionmaker[Session]) -> str:
    with sessions.begin() as db:
        db.add(User(id="test-user-id", email="test@example.com", password_hash=hash_password("test-password"), is_active=True))
        db.add(Workspace(id="test_workspace", name="Test Workspace"))
        db.flush()
        db.add(WorkspaceMember(id=str(uuid4()), user_id="test-user-id", workspace_id="test_workspace", role="owner"))
        source = SourceRecord(id=str(uuid4()), workspace_id="test_workspace", title="test_video.mp4", source_type="upload", status="completed", checksum="abc123")
        db.add(source)
        db.flush()
        db.add(SourceRights(source_id=source.id, rights_declaration="owned"))
        media = MediaAsset(id=str(uuid4()), source_id=source.id, workspace_id="test_workspace", storage_key="videos/test_video.mp4", checksum="abc123", container="videos", video_codec="h264", audio_codec="aac", duration_ms=20000, width=1920, height=1080, validation_status="ready", asset_role="original")
        db.add(media)
        return media.id


def identity(media_id: str) -> str:
    payload = {"transcription_version": 1, "media_asset_id": media_id, "params": {}}
    return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def enqueue(sessions: sessionmaker[Session], media_id: str, *, workspace_id: str = "test_workspace", status: str = "queued", identity_hash: str | None = None, failed_job_id: str | None = None) -> tuple[str, str]:
    with sessions.begin() as db:
        job = ProcessingJob(id=str(uuid4()), workspace_id=workspace_id, job_kind="transcription", identity_hash=identity_hash or identity(media_id), status=status, submitted_by_user_id="test-user-id")
        db.add(job)
        db.flush()
        event = OutboxEvent(aggregate_id=job.id, event_type="job.dispatch", payload={"version": 1, "job_kind": "transcription", "media_asset_id": media_id, "params": {}, **({"failed_job_id": failed_job_id} if failed_job_id else {})}, status="pending")
        db.add(event)
        db.flush()
        return job.id, event.event_id


def transcription_result(text: str = "Hello world.") -> TranscriptionResult:
    return TranscriptionResult(full_text=text, language="en", segments=[SegmentResult(start_ms=0, end_ms=10000, text=text, confidence=0.95, speaker="SPEAKER_00", word_alignments=[WordAlignment(word="Hello", start_ms=0, end_ms=500, confidence=0.98), WordAlignment(word="world", start_ms=500, end_ms=1000, confidence=0.96)])], provider_metadata={"language": "en"})


def run_worker(sessions: sessionmaker[Session], job_id: str, event_id: str, result: TranscriptionResult | None = None, failure: Exception | None = None, chunks: list[AudioChunk] | None = None):
    chunks = chunks or [AudioChunk(path=Path("chunk.wav"), start_ms=0, end_ms=10000, chunk_index=0)]
    with patch("app.services.transcription_job.create_capability_registry") as registry_factory, patch("app.services.transcription_job.AudioExtractor") as extractor_class, patch("app.services.transcription_job._get_media_file_path", return_value="dummy.mp4"), patch("app.services.transcription_job.os.path.exists", return_value=True):
        provider = Mock(provider_name="whisperx", model_id="whisper-large-v3")
        provider.transcribe = AsyncMock(side_effect=failure) if failure else AsyncMock(return_value=result or transcription_result())
        registry_factory.return_value.get_transcription_provider.return_value = provider
        extractor_class.return_value.extract_audio = AsyncMock(return_value=ExtractionResult(audio_path=Path("audio.wav"), duration_ms=10000, chunks=chunks, sample_rate=16000, channels=1))
        response = _consume(sessions, job_id, event_id)
        return response, provider, extractor_class


def test_worker_persists_source_relative_segments_and_reloads(sessions, media_asset_id):
    job_id, event_id = enqueue(sessions, media_asset_id)
    response, _, _ = run_worker(sessions, job_id, event_id)
    assert response["status"] == "succeeded"
    with sessions() as db:
        transcript = db.scalar(select(Transcript).where(Transcript.media_asset_id == media_asset_id))
        media = db.get(MediaAsset, media_asset_id)
        assert transcript.source_id == media.source_id
        assert transcript.workspace_id == "test_workspace"
        assert (transcript.provider, transcript.model, transcript.version, transcript.status) == ("whisperx", "whisper-large-v3", 1, "completed")
        assert transcript.full_text == "Hello world."
        assert transcript.created_at is not None and transcript.updated_at is not None
        segment = db.scalar(select(TranscriptSegment).where(TranscriptSegment.transcript_id == transcript.id))
        assert (segment.start_ms, segment.end_ms, segment.speaker) == (0, 10000, "SPEAKER_00")
        assert segment.word_alignments[0] == {"word": "Hello", "start_ms": 0, "end_ms": 500, "confidence": 0.98}


def test_worker_replay_is_idempotent(sessions, media_asset_id):
    job_id, event_id = enqueue(sessions, media_asset_id)
    run_worker(sessions, job_id, event_id)
    replay, _, _ = run_worker(sessions, job_id, event_id)
    assert replay["idempotent"] is True
    with sessions() as db:
        assert len(db.scalars(select(Transcript).where(Transcript.media_asset_id == media_asset_id)).all()) == 1


def test_worker_denies_foreign_workspace_before_provider_or_storage(sessions, media_asset_id):
    job_id, event_id = enqueue(sessions, media_asset_id, workspace_id="other_workspace")
    with pytest.raises(Exception):
        run_worker(sessions, job_id, event_id)
    with sessions() as db:
        assert db.get(ProcessingJob, job_id).status == "failed"
        assert db.scalars(select(Transcript)).all() == []


def test_worker_retry_preserves_lineage(sessions, media_asset_id):
    failed_id, _ = enqueue(sessions, media_asset_id, status="failed")
    retry_hash = sha256(transcription_retry_identity(failed_id).encode()).hexdigest()
    retry_id, retry_event = enqueue(sessions, media_asset_id, identity_hash=retry_hash, failed_job_id=failed_id)
    response, _, _ = run_worker(sessions, retry_id, retry_event, transcription_result("Retry transcript."))
    assert response["status"] == "succeeded"
    with sessions() as db:
        assert db.scalar(select(Transcript).where(Transcript.media_asset_id == media_asset_id)).full_text == "Retry transcript."


def test_worker_records_bounded_retry_without_sensitive_error(sessions, media_asset_id):
    job_id, event_id = enqueue(sessions, media_asset_id)
    with pytest.raises(RetryAnalysis):
        run_worker(sessions, job_id, event_id, failure=Exception("private provider transcript and token must not persist"))
    with sessions() as db:
        job = db.get(ProcessingJob, job_id)
        assert job.status == "retrying"
        assert job.attempt_count == 1
        assert job.error == {"code": "transcription_failed"}
        assert "private" not in str(job.error)
    assert MAX_ATTEMPTS == 4


def test_worker_emits_completion_outbox(sessions, media_asset_id):
    job_id, event_id = enqueue(sessions, media_asset_id)
    run_worker(sessions, job_id, event_id)
    with sessions() as db:
        completion = db.scalar(select(OutboxEvent).where(OutboxEvent.aggregate_id == job_id, OutboxEvent.event_type == "job.completed"))
        assert completion.status == "pending"
        assert completion.payload["media_asset_id"] == media_asset_id
        assert completion.payload["segment_count"] == 1
