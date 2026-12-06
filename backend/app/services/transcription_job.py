"""ING-003 Transcription Celery job pipeline."""

import asyncio
import logging
import os  # noqa: F401 - used in tests via patch
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import cast

from celery import shared_task
from celery.exceptions import Reject
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.models import (
    MediaAsset,
    OutboxEvent,
    ProcessingJob,
    SourceRecord,
    Transcript,
    TranscriptSegment,
    new_uuid,
    utc_now,
)
from app.db.scene_rights import SceneRightsBlocked, check_scene_rights
from app.db.session import get_sync_session_factory
from app.db.workspace_auth import WorkspaceAuthorizationBlocked, check_job_workspace_owner
from app.services.audio_extractor import AudioExtractor
from app.services.capability_registry import create_capability_registry
from app.services.transcription_provider import (
    SegmentResult,
    TranscriptionRequest,
    TranscriptionResult,
    WordAlignment,
)

logger = logging.getLogger(__name__)
# Lease must exceed audio extraction + transcription timeouts
LEASE = timedelta(minutes=15)
MAX_ATTEMPTS = 4


def _get_media_file_path(media_asset: MediaAsset, settings: object) -> str:
    """Get absolute path to media file."""
    if media_asset.storage_key.startswith("/"):
        return media_asset.storage_key
    else:
        return str(Path(settings.LOCAL_STORAGE_PATH) / media_asset.storage_key)


def _merge_overlapping_segments(segments: list[SegmentResult]) -> list[SegmentResult]:
    """
    Merge overlapping segments from different chunks.
    Keeps the segment with higher confidence in overlap regions.
    """
    if not segments:
        return []

    sorted_segments = sorted(segments, key=lambda s: s.start_ms)
    merged: list[SegmentResult] = []

    for segment in sorted_segments:
        if not merged:
            merged.append(segment)
            continue

        last = merged[-1]

        if segment.start_ms < last.end_ms:
            # overlap_ms = last.end_ms - segment.start_ms  # unused

            if segment.confidence and last.confidence and segment.confidence > last.confidence:
                trimmed_last = SegmentResult(
                    start_ms=last.start_ms,
                    end_ms=segment.start_ms,
                    text=last.text,
                    speaker=last.speaker,
                    confidence=last.confidence,
                    word_alignments=last.word_alignments,
                )
                merged[-1] = trimmed_last
                if segment.end_ms > segment.start_ms:
                    merged.append(segment)
            else:
                trimmed_segment = SegmentResult(
                    start_ms=last.end_ms,
                    end_ms=segment.end_ms,
                    text=segment.text,
                    speaker=segment.speaker,
                    confidence=segment.confidence,
                    word_alignments=segment.word_alignments,
                )
                if trimmed_segment.end_ms > trimmed_segment.start_ms:
                    merged.append(trimmed_segment)
        else:
            merged.append(segment)

    return merged


class ClaimUnavailable(Exception):
    """Another attempt owns this job. Redeliver rather than acknowledging the work."""
    pass


class RetryAnalysis(Exception):
    """Durable attempt failed, with retry budget remaining."""
    pass


def _locked_job(db: Session, job_id: str) -> ProcessingJob:
    if db.get_bind().dialect.name == "sqlite":
        db.execute(text("BEGIN IMMEDIATE"))
    job = db.get(ProcessingJob, job_id, with_for_update=True)
    if job is None or job.job_kind != "transcription":
        raise ValueError("Invalid transcription job")
    return job


def _inputs(db: Session, job: ProcessingJob, event_id: str):
    event = db.get(OutboxEvent, event_id)
    if (
        event is None
        or event.aggregate_type != "processing_job"
        or event.aggregate_id != job.id
        or event.event_type != "job.dispatch"
    ):
        raise ValueError("Invalid transcription dispatch event")
    payload = event.payload
    if (
        not isinstance(payload, dict)
        or type(payload.get("version")) is not int
        or payload["version"] != 1
        or payload.get("job_kind") != job.job_kind
        or not isinstance(payload.get("media_asset_id"), str)
    ):
        raise ValueError("Invalid transcription dispatch payload")
    predecessor = payload.get("failed_job_id")
    media = db.get(MediaAsset, payload["media_asset_id"])
    if media is None:
        return None, predecessor
    # Do not raise on workspace mismatch; let denial logic in _consume handle it
    if (
        media.asset_role != "original"
        or (job.source_video_id is not None and media.source_id != job.source_video_id)
    ):
        raise ValueError("Invalid media for transcription job")
    db.expunge(media)
    return media, predecessor


def _fenced(db: Session, job_id: str, token: str, *, renew: bool = False, **values: object) -> None:
    db.expire_all()
    pg = db.get_bind().dialect.name == "postgresql"
    if pg:
        clock = func.clock_timestamp()
        if renew:
            values["lease_until"] = clock + LEASE
    else:
        now = utc_now()
        clock = now
        if renew:
            values["lease_until"] = now + LEASE
    owned = db.scalar(
        update(ProcessingJob)
        .where(
            ProcessingJob.id == job_id,
            ProcessingJob.lease_owner == token,
            ProcessingJob.status == "running",
            ProcessingJob.lease_until > clock,
        )
        .values(**values)
        .returning(ProcessingJob.id)
    )
    if owned is None:
        raise ClaimUnavailable


def _consume(sessions: sessionmaker[Session], job_id: str, event_id: str) -> dict[str, object]:
    token = new_uuid()
    # Store values that persist across transaction boundaries
    media_asset_id: str | None = None
    denial: str | None = None
    exhausted = False
    attempt = 0

    with sessions.begin() as db:
        job = _locked_job(db, job_id)
        media, predecessor = _inputs(db, job, event_id)
        pg = db.get_bind().dialect.name == "postgresql"
        now = db.execute(select(func.clock_timestamp())).scalar_one() if pg else utc_now()
        if job.status == "succeeded":
            event = db.get(OutboxEvent, event_id)
            media_asset_id_val = (
                event.payload.get("media_asset_id") if event and event.payload else None
            )
            count = (
                db.scalar(
                    select(func.count(Transcript.id)).where(
                        Transcript.media_asset_id == media_asset_id_val
                    )
                )
                if media_asset_id_val
                else 0
            )
            return {
                "status": "succeeded",
                "job_id": job_id,
                "transcripts_created": count or 0,
                "idempotent": True,
            }
        if job.status not in {"queued", "running", "retrying"}:
            raise ValueError(f"Cannot execute transcription job in state {job.status}")
        lease_until = job.lease_until
        if lease_until is not None and lease_until.tzinfo is None:
            lease_until = lease_until.replace(tzinfo=UTC)
        if lease_until is not None and lease_until > now:
            raise ClaimUnavailable
        exhausted = job.attempt_count >= MAX_ATTEMPTS
        denial = (
            "transcription_media_missing"
            if media is None or media.workspace_id != job.workspace_id
            else None
        )
        try:
            check_job_workspace_owner(db, job)
        except WorkspaceAuthorizationBlocked:
            denial = "workspace_authorization_blocked"
        if media is not None and denial is None:
            try:
                check_scene_rights(db, job.workspace_id, media.id)
            except SceneRightsBlocked:
                denial = "rights_declaration_blocked"
        if denial or exhausted:
            job.current_stage = "failed"
            job.status, job.completed_at = "failed", now
            job.error = {"code": denial or "transcription_attempts_exhausted"}
            job.lease_owner = job.lease_until = None
        else:
            job.attempt_count += 1
            job.status, job.lease_owner, job.lease_until = "running", token, now + LEASE
            job.started_at = job.started_at or now
            job.current_stage, job.progress_percent, job.error = "started", 0, None
            attempt = job.attempt_count
        # Store values needed after this transaction
        # (workspace_id not currently used after this point)
        _ = job.workspace_id
        # Get media_asset_id from outbox event for later use
        event = db.get(OutboxEvent, event_id)
        media_asset_id = event.payload.get("media_asset_id") if event and event.payload else None

    if media_asset_id is None:
        raise ValueError("Transcription job media asset not found")
    if denial == "rights_declaration_blocked":
        raise SceneRightsBlocked
    if denial == "workspace_authorization_blocked":
        raise WorkspaceAuthorizationBlocked("Workspace ownership is no longer active")
    if denial == "transcription_media_missing":
        raise ValueError("MediaAsset not found")
    if exhausted:
        raise RuntimeError("Transcription attempt limit reached")

    settings = get_settings()

    def progress(percent: int, stage: str, count: int) -> None:
        with sessions.begin() as db:
            _fenced(db, job_id, token, renew=True, current_stage=stage, progress_percent=percent)

    try:
        # Step 1: Get source_record
        with sessions.begin() as db:
            media = db.get(MediaAsset, media_asset_id)
            if media is None:
                raise ValueError("MediaAsset not found")
            source_record = db.get(SourceRecord, media.source_id)
            if not source_record:
                raise ValueError("SourceRecord not found")
            source_record.status = "transcribing"
            source_record.updated_at = utc_now()

        progress(10, "audio_extraction", 0)

        # Step 2: Extract audio
        audio_extractor = AudioExtractor(
            ffmpeg_path=settings.FFMPEG_PATH,
            ffprobe_path=settings.FFPROBE_PATH,
            chunk_duration_ms=settings.CHUNK_DURATION_SECONDS * 1000,
            overlap_ms=settings.CHUNK_OVERLAP_SECONDS * 1000,
        )

        # Get media file path in a new transaction
        with sessions.begin() as db:
            media = db.get(MediaAsset, media_asset_id)
            if media is None:
                raise ValueError("MediaAsset not found")
            media_path = _get_media_file_path(media, settings)
        if not Path(media_path).exists():
            raise FileNotFoundError(f"Media file not found: {media_path}")

        extraction_result = asyncio.run(audio_extractor.extract_audio(
            input_path=Path(media_path),
                    output_dir=Path(settings.LOCAL_STORAGE_PATH) / "audio_chunks" / media_asset_id,
        ))

        logger.info(f"Extracted {len(extraction_result.chunks)} audio chunks")
        progress(30, "transcription", len(extraction_result.chunks))

        # Step 3: Select provider
        capability_registry = create_capability_registry(settings)

        provider = capability_registry.get_transcription_provider(
            hint=None,  # Provider hint comes from job payload params
            language=None,
            diarization=False,
            word_alignments=False,
        )

        logger.info(f"Selected provider: {provider.provider_name} ({provider.model_id})")

        # Step 4: Transcribe each chunk
        all_segments: list[SegmentResult] = []
        chunks_processed = 0
        total_duration_ms = 0
        provider_metadata: dict[str, str] = {
            "provider": provider.provider_name,
            "model": provider.model_id,
            "started_at": datetime.now(UTC).isoformat(),
        }

        # Extract params from job payload
        with sessions.begin() as db:
            event = db.get(OutboxEvent, event_id)
            params = event.payload.get("params", {}) if event else {}

        for chunk in extraction_result.chunks:
            assert isinstance(chunk.start_ms, int)
            assert isinstance(chunk.end_ms, int)
            request = TranscriptionRequest(
                audio_path=chunk.path,
                language=params.get("language"),
                diarization=params.get("diarization", False),
                word_alignments=params.get("word_alignments", False),
                metadata={
                    "chunk_index": chunk.chunk_index,
                    "chunk_start_ms": chunk.start_ms,
                    "chunk_end_ms": chunk.end_ms,
                                "media_asset_id": media_asset_id,
                },
            )

            result: TranscriptionResult = asyncio.run(provider.transcribe(request))

            for segment in result.segments:
                adjusted_words: list[WordAlignment] = []
                if segment.word_alignments:
                    for w in segment.word_alignments:
                        wa = cast(WordAlignment, w)
                        adjusted_words.append(WordAlignment(
                            word=wa.word,
                            start_ms=wa.start_ms + chunk.start_ms,
                            end_ms=wa.end_ms + chunk.start_ms,
                            confidence=wa.confidence,
                        ))

                adjusted_segment = SegmentResult(
                    start_ms=segment.start_ms + chunk.start_ms,
                    end_ms=segment.end_ms + chunk.start_ms,
                    text=segment.text,
                    speaker=segment.speaker,
                    confidence=segment.confidence,
                    word_alignments=adjusted_words if adjusted_words else None,
                )
                all_segments.append(adjusted_segment)

            chunks_processed += 1
            total_duration_ms += chunk.end_ms - chunk.start_ms
            progress_percent = 30 + 50 * chunks_processed // len(extraction_result.chunks)
            progress(progress_percent, "transcription", len(extraction_result.chunks))

            if result.provider_metadata:
                if "language" in result.provider_metadata:
                    provider_metadata["detected_language"] = result.provider_metadata["language"]
                if "duration" in result.provider_metadata:
                    provider_metadata["provider_duration"] = result.provider_metadata["duration"]

        provider_metadata["completed_at"] = datetime.now(UTC).isoformat()
        provider_metadata["chunks_processed"] = str(chunks_processed)
        provider_metadata["total_duration_ms"] = str(total_duration_ms)

        # Step 5: Merge segments
        merged_segments = _merge_overlapping_segments(all_segments)
        logger.info(f"Merged {len(all_segments)} segments into {len(merged_segments)}")
        progress(85, "saving_transcript", len(merged_segments))

        # Step 6: Store Transcript and TranscriptSegments
        with sessions.begin() as db:
            media = db.get(MediaAsset, media_asset_id)
            if media is None:
                raise ValueError("MediaAsset not found")
            source_record = db.get(SourceRecord, media.source_id)
            if source_record is None:
                raise ValueError("SourceRecord not found")

            transcript = Transcript(
                id=str(uuid.uuid4()),
                source_id=source_record.id,
                workspace_id=source_record.workspace_id,
                media_asset_id=media_asset_id,
                provider=provider.provider_name,
                model=provider.model_id,
                language=params.get("language")
                or provider_metadata.get("detected_language", "unknown"),
                full_text=" ".join(s.text for s in merged_segments),
                status="completed",
                version=1,
                validation_error=None,
                created_at=utc_now(),
                updated_at=utc_now(),
            )
            db.add(transcript)
            db.flush()

            for _i, segment in enumerate(merged_segments):
                word_alignments_json = None
                if segment.word_alignments:
                    word_alignments_json = [
                        {
                            "word": w.word,
                            "start_ms": w.start_ms,
                            "end_ms": w.end_ms,
                            "confidence": w.confidence,
                        }
                        for w in segment.word_alignments
                    ]

                transcript_segment = TranscriptSegment(
                    id=str(uuid.uuid4()),
                    transcript_id=transcript.id,
                    start_ms=segment.start_ms,
                    end_ms=segment.end_ms,
                    text=segment.text,
                    confidence=segment.confidence,
                    speaker=segment.speaker,
                    word_alignments=word_alignments_json,
                    created_at=utc_now(),
                )
                # sequence_index is not a persisted field - segments are ordered by start_ms
                db.add(transcript_segment)

            source_record.status = "transcribed"
            source_record.updated_at = utc_now()

            # Capture transcript_id before this transaction commits and object expires
            transcript_id = transcript.id

        progress(95, "authorizing", 0)

        # Step 7: Final authorization check and commit
        with sessions.begin() as db:
            _fenced(
                db, job_id, token,
                status="succeeded",
                progress_percent=100,
                current_stage="complete",
                completed_at=utc_now(),
                lease_owner=None,
                lease_until=None,
            )
            if predecessor is not None:
                # Clean up predecessor's transcripts (replacement semantics)
                db.scalars(
                    delete(Transcript)
                    .where(
                        Transcript.media_asset_id == media_asset_id,
                        Transcript.id != transcript_id
                    )
                    .returning(Transcript.id)
                ).all()

            payload = {
                "media_asset_id": media_asset_id,
                "transcript_id": transcript_id,
                "segment_count": len(merged_segments),
            }
            db.add(OutboxEvent(aggregate_id=job_id, event_type="job.completed", payload=payload))
            return {
                "status": "succeeded",
                "job_id": job_id,
                "transcript_id": transcript_id,
                "idempotent": False
            }

    except ClaimUnavailable:
        raise
    except Exception as exc:
        retry = attempt < MAX_ATTEMPTS
        with sessions.begin() as db:
            _fenced(
                db, job_id, token,
                status="retrying" if retry else "failed",
                error={
                    "code": "transcription_failed"
                },
                current_stage="failed",
                completed_at=None if retry else utc_now(),
                lease_owner=None,
                lease_until=None,
            )
            db.add(OutboxEvent(
                aggregate_id=job_id,
                event_type="job.retrying" if retry else "job.failed",
                payload={"code": "transcription_failed", "attempt": attempt},
            ))
        if retry:
            raise RetryAnalysis("Transcription failed; retrying") from exc
        raise


@shared_task(
    name="clipyantra.jobs.transcription.v1",
    bind=True,
    acks_late=True,
    reject_on_worker_lost=True,
    max_retries=None,
    default_retry_delay=60,
)
def transcribe_media_asset_v1(
    self: object, *, job_id: str, event_id: str, version: int
) -> dict[str, object]:
    if type(version) is not int or version != 1 or not job_id or not event_id:
        raise ValueError("Invalid transcription task envelope")
    try:
        return _consume(get_sync_session_factory(), job_id, event_id)
    except (ClaimUnavailable, RetryAnalysis, OperationalError) as exc:
        try:
            raise self.retry(exc=exc) from exc
        except Reject as publication_failure:
            raise Reject(
                "transcription retry publication failed",
                requeue=True
            ) from publication_failure


# Legacy task - disabled
@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def transcribe_media_asset(
    self: object,
    media_asset_id: str,
    provider_hint: str | None = None,
    language: str | None = None,
    diarization: bool = False,
    word_alignments: bool = False
) -> dict:
    """Legacy media-ID task cannot establish ownership; disabled."""
    raise WorkspaceAuthorizationBlocked("Legacy media-only transcription is disabled")


@shared_task(bind=True, max_retries=1)
def retry_failed_transcription(self: object, media_asset_id: str) -> dict:
    """Legacy retry disabled."""
    raise WorkspaceAuthorizationBlocked("Legacy media-only transcription retry is disabled")

