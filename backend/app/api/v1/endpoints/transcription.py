"""ING-003 Transcription Endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_current_principal, get_current_workspace_id, get_db_session
from app.db.job_repository import JobRepository, RetryConflict, RetryTargetNotFound
from app.db.models import MediaAsset, Transcript, TranscriptSegment, utc_now
from app.db.scene_rights import SceneRightsBlocked
from app.db.session import get_db
from app.schemas.transcription import (
    TranscribeRequest,
    TranscriptionJobStatusResponse,
    TranscriptionRequest,
    TranscriptionRetryRequest,
    TranscriptionStatusResponse,
    TranscriptListResponse,
    TranscriptResponse,
    TranscriptSegmentResponse,
)
from app.services.auth import AuthPrincipal

router = APIRouter(prefix="/media-assets", tags=["transcription"])


@router.post(
    "/{media_asset_id}/transcribe",
    response_model=TranscriptionJobStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start transcription of a media asset",
    description="Queue a transcription job for the specified media asset",
)
async def start_transcription(
    media_asset_id: UUID,
    request: TranscribeRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    principal: "AuthPrincipal" = Depends(get_current_principal),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> TranscriptionJobStatusResponse:
    """Start transcription job for a media asset."""
    job_repo = JobRepository(sessions)

    # Build transcription request schema
    transcription_request = TranscriptionRequest(
        provider_hint=request.provider_hint,
        language=request.language,
        diarization=request.diarization,
        word_alignments=request.word_alignments,
    )

    try:
        job_id, identity_hash = job_repo.reserve_transcription(
            workspace_id=workspace_id,
            media_asset_id=str(media_asset_id),
            request=transcription_request,
            submitted_by_user_id=principal.user_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except SceneRightsBlocked:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Source rights declaration blocks transcription",
        )

    return TranscriptionJobStatusResponse(
        job_id=job_id,
        media_asset_id=str(media_asset_id),
        status="queued",
        progress_percent=0,
    )


@router.get(
    "/{media_asset_id}/transcription",
    response_model=TranscriptionStatusResponse,
    summary="Get transcription status for a media asset",
    description="Get the current transcription status and transcript if completed",
)
async def get_transcription_status(
    media_asset_id: UUID,
    workspace_id: str = Depends(get_current_workspace_id),
    principal: AuthPrincipal = Depends(get_current_principal),
    sessions: sessionmaker[Session] = Depends(get_db_session),
    db: AsyncSession = Depends(get_db),
) -> TranscriptionStatusResponse:
    """Get transcription status for a media asset."""
    # Verify media asset exists and belongs to workspace
    media_asset = await db.get(MediaAsset, str(media_asset_id))
    if not media_asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MediaAsset {media_asset_id} not found",
        )
    if media_asset.workspace_id != workspace_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MediaAsset {media_asset_id} not found",
        )

    # Get latest transcript for this media asset
    result = await db.execute(
        select(Transcript)
        .where(Transcript.media_asset_id == str(media_asset_id))
        .order_by(Transcript.created_at.desc())
    )
    transcript = result.scalars().first()

    segment_count = 0
    total_duration_ms = 0
    if transcript:
        # Load segments
        segments_result = await db.execute(
            select(TranscriptSegment)
            .where(TranscriptSegment.transcript_id == str(transcript.id))
            .order_by(TranscriptSegment.start_ms)
        )
        segments = segments_result.scalars().all()
        segment_count = len(segments)
        total_duration_ms = sum(s.end_ms - s.start_ms for s in segments) if segments else 0

    return TranscriptionStatusResponse(
        media_asset_id=str(media_asset_id),
        source_status="transcribed" if transcript else "ready",
        transcript_id=transcript.id if transcript else None,
        provider=transcript.provider if transcript else None,
        model=transcript.model if transcript else None,
        language=transcript.language if transcript else None,
        full_text=transcript.full_text if transcript else None,
        segment_count=segment_count,
        total_duration_ms=total_duration_ms,
        created_at=transcript.created_at if transcript else None,
        updated_at=transcript.updated_at if transcript else None,
    )


@router.post(
    "/{media_asset_id}/transcribe/retry",
    response_model=TranscriptionJobStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Retry transcription for a media asset",
    description="Retry a previously failed transcription job",
)
async def retry_transcription_endpoint(
    media_asset_id: UUID,
    request: TranscribeRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    principal: AuthPrincipal = Depends(get_current_principal),
    sessions: sessionmaker[Session] = Depends(get_db_session),
) -> TranscriptionJobStatusResponse:
    """Retry transcription for a media asset."""
    job_repo = JobRepository(sessions)

    # First, find the failed job for this media asset
    # We need to find the ProcessingJob that failed
    from sqlalchemy import String, cast
    from sqlalchemy import select as sql_select

    from app.db.models import OutboxEvent, ProcessingJob

    with sessions() as db:
        failed_job = db.execute(
            sql_select(ProcessingJob)
            .join(OutboxEvent, OutboxEvent.aggregate_id == ProcessingJob.id)
            .where(
                ProcessingJob.workspace_id == workspace_id,
                ProcessingJob.submitted_by_user_id == principal.user_id,
                ProcessingJob.job_kind == "transcription",
                ProcessingJob.status == "failed",
                OutboxEvent.event_type == "job.dispatch",
                cast(OutboxEvent.payload["media_asset_id"], String) == str(media_asset_id),
            )
            .order_by(ProcessingJob.created_at.desc())
        ).scalars().first()

        if not failed_job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No failed transcription job found for this media asset",
            )

        # Build transcription request schema
        transcription_request = TranscriptionRetryRequest(
            failed_job_id=failed_job.id,
        )

        try:
            job_id, identity_hash = job_repo.reserve_transcription_retry(
                workspace_id=workspace_id,
                media_asset_id=str(media_asset_id),
                request=transcription_request,
                submitted_by_user_id=principal.user_id,
            )
        except RetryTargetNotFound:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No failed transcription job found for this media asset",
            )
        except RetryConflict as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )

    return TranscriptionJobStatusResponse(
        job_id=job_id,
        media_asset_id=str(media_asset_id),
        status="queued",
        progress_percent=0,
    )


@router.get(
    "/{media_asset_id}/transcripts",
    response_model=list[TranscriptListResponse],
    summary="List transcripts for a media asset",
    description="Get all transcripts for the specified media asset",
)
async def list_transcripts(
    media_asset_id: UUID,
    workspace_id: str = Depends(get_current_workspace_id),
    principal: AuthPrincipal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
) -> list[TranscriptListResponse]:
    """List all transcripts for a media asset."""
    # Verify media asset exists and belongs to workspace
    media_asset = await db.get(MediaAsset, str(media_asset_id))
    if not media_asset or media_asset.workspace_id != workspace_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MediaAsset {media_asset_id} not found",
        )

    result = await db.execute(
        select(Transcript)
        .where(Transcript.media_asset_id == str(media_asset_id))
        .order_by(Transcript.created_at.desc())
    )
    transcripts = result.scalars().all()

    return [
        TranscriptListResponse(
            id=t.id,
            media_asset_id=t.media_asset_id,
            provider_name=t.provider,
            model_id=t.model,
            language=t.language,
            segment_count=len(t.segments) if t.segments else 0,
            total_duration_ms=sum(s.end_ms - s.start_ms for s in t.segments) if t.segments else 0,
            created_at=t.created_at,
        )
        for t in transcripts
    ]


@router.get(
    "/{media_asset_id}/transcripts/{transcript_id}",
    response_model=TranscriptResponse,
    summary="Get transcript by ID",
    description="Get full transcript with segments",
)
async def get_transcript(
    media_asset_id: UUID,
    transcript_id: UUID,
    workspace_id: str = Depends(get_current_workspace_id),
    principal: AuthPrincipal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
) -> TranscriptResponse:
    """Get transcript by ID with all segments."""
    # Verify media asset exists and belongs to workspace
    media_asset = await db.get(MediaAsset, str(media_asset_id))
    if not media_asset or media_asset.workspace_id != workspace_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MediaAsset {media_asset_id} not found",
        )

    transcript = await db.get(Transcript, str(transcript_id))
    if not transcript:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transcript {transcript_id} not found",
        )

    # Verify transcript belongs to this media asset
    if transcript.media_asset_id != str(media_asset_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transcript {transcript_id} not found for MediaAsset {media_asset_id}",
        )

    # Load segments
    result = await db.execute(
        select(TranscriptSegment)
        .where(TranscriptSegment.transcript_id == str(transcript_id))
        .order_by(TranscriptSegment.start_ms)
    )
    segments = result.scalars().all()

    # Add sequence_index based on ordered segments
    for idx, segment in enumerate(segments):
        segment.sequence_index = idx  # type: ignore[attr-defined]

    return TranscriptResponse(
        id=transcript.id,
        media_asset_id=transcript.media_asset_id,
        provider_name=transcript.provider,
        model_id=transcript.model,
        language=transcript.language,
        full_text=transcript.full_text,
        segment_count=len(segments) if segments else 0,
        total_duration_ms=sum(s.end_ms - s.start_ms for s in segments) if segments else 0,
        provider_metadata={},
        segments=[
            TranscriptSegmentResponse(
                id=segment.id,
                sequence_index=idx,
                start_ms=segment.start_ms,
                end_ms=segment.end_ms,
                text=segment.text,
                confidence=segment.confidence,
                speaker=segment.speaker,
                word_alignments=None,
            )
            for idx, segment in enumerate(segments)
        ],
        created_at=transcript.created_at,
        updated_at=transcript.updated_at,
    )


@router.post(
    "/{media_asset_id}/transcripts/{transcript_id}/retry",
    response_model=TranscriptionJobStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Retry failed transcription",
    description="Retry a previously failed transcription job",
)
async def retry_transcription(
    media_asset_id: UUID,
    transcript_id: UUID,
    workspace_id: str = Depends(get_current_workspace_id),
    principal: AuthPrincipal = Depends(get_current_principal),
    sessions: sessionmaker[Session] = Depends(get_db_session),
    db: AsyncSession = Depends(get_db),
) -> TranscriptionJobStatusResponse:
    """Retry a failed transcription."""
    # Verify media asset exists and belongs to workspace
    media_asset = await db.get(MediaAsset, str(media_asset_id))
    if not media_asset or media_asset.workspace_id != workspace_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MediaAsset {media_asset_id} not found",
        )

    transcript = await db.get(Transcript, str(transcript_id))
    if not transcript:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transcript {transcript_id} not found",
        )

    if transcript.media_asset_id != str(media_asset_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transcript {transcript_id} not found for MediaAsset {media_asset_id}",
        )

    # Find the failed job for this transcript
    job_repo = JobRepository(sessions)

    from sqlalchemy import select as sql_select

    from app.db.models import OutboxEvent, ProcessingJob

    with sessions() as db_sync:
        failed_job = db_sync.execute(
            sql_select(ProcessingJob)
            .join(OutboxEvent, OutboxEvent.aggregate_id == ProcessingJob.id)
            .where(
                ProcessingJob.workspace_id == workspace_id,
                ProcessingJob.submitted_by_user_id == principal.user_id,
                ProcessingJob.job_kind == "transcription",
                ProcessingJob.status == "failed",
                OutboxEvent.event_type == "job.dispatch",
                OutboxEvent.payload["media_asset_id"].astext == str(media_asset_id),
            )
            .order_by(ProcessingJob.created_at.desc())
        ).scalars().first()

        if not failed_job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No failed transcription job found for this media asset",
            )

        transcription_request = TranscriptionRetryRequest(
            failed_job_id=failed_job.id,
        )

        try:
            job_id, identity_hash = job_repo.reserve_transcription_retry(
                workspace_id=workspace_id,
                media_asset_id=str(media_asset_id),
                request=transcription_request,
                submitted_by_user_id=principal.user_id,
            )
        except RetryTargetNotFound:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No failed transcription job found for this media asset",
            )
        except RetryConflict as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )

    return TranscriptionJobStatusResponse(
        job_id=job_id,
        media_asset_id=str(media_asset_id),
        status="queued",
        progress_percent=0,
    )
# --- TRN-002: Transcription fallback policy and history routes ---

from app.repositories.transcription_repository import TranscriptionRepository  # noqa: E402
from app.schemas.transcription import (  # noqa: E402
    FallbackHistoryListResponse,
    FallbackHistoryResponse,
    FallbackPolicyRequest,
    FallbackPolicyResponse,
)


@router.get(
    "/{media_asset_id}/transcription-fallback-policy",
    response_model=FallbackPolicyResponse,
    summary="Get workspace fallback policy",
    description="Get the transcription fallback policy configuration for a workspace",
)
async def get_fallback_policy(
    media_asset_id: UUID,
    workspace_id: str = Depends(get_current_workspace_id),
    principal: AuthPrincipal = Depends(get_current_principal),
    sessions: sessionmaker[Session] = Depends(get_db_session),
    db: AsyncSession = Depends(get_db),
) -> FallbackPolicyResponse:
    """Get fallback policy for the workspace."""
    # Verify media asset exists and belongs to workspace
    media_asset = await db.get(MediaAsset, str(media_asset_id))
    if not media_asset or media_asset.workspace_id != workspace_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MediaAsset {media_asset_id} not found",
        )

    repo = TranscriptionRepository(sessions)
    policy = repo.get_fallback_policy(workspace_id)
    if policy is None:
        # Return a default policy if none configured
        return FallbackPolicyResponse(
            id="",
            workspace_id=workspace_id,
            enabled=True,
            provider_chain=["whisperx", "deepgram"],
            max_attempts=3,
            retry_delay_ms=1000,
            created_at=utc_now(),
            updated_at=utc_now(),
        )

    return FallbackPolicyResponse.model_validate(policy)


@router.patch(
    "/{media_asset_id}/transcription-fallback-policy",
    response_model=FallbackPolicyResponse,
    summary="Update workspace fallback policy",
    description="Update the transcription fallback policy for a workspace",
)
async def update_fallback_policy(
    media_asset_id: UUID,
    request: FallbackPolicyRequest,
    workspace_id: str = Depends(get_current_workspace_id),
    principal: AuthPrincipal = Depends(get_current_principal),
    sessions: sessionmaker[Session] = Depends(get_db_session),
    db: AsyncSession = Depends(get_db),
) -> FallbackPolicyResponse:
    """Update fallback policy for the workspace."""
    # Verify media asset exists and belongs to workspace
    media_asset = await db.get(MediaAsset, str(media_asset_id))
    if not media_asset or media_asset.workspace_id != workspace_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MediaAsset {media_asset_id} not found",
        )

    repo = TranscriptionRepository(sessions)
    policy = repo.upsert_fallback_policy(
        workspace_id=workspace_id,
        enabled=request.enabled,
        provider_chain=request.provider_chain[: request.max_attempts],
        max_attempts=request.max_attempts,
        retry_delay_ms=request.retry_delay_ms,
    )

    return FallbackPolicyResponse.model_validate(policy)


@router.get(
    "/{media_asset_id}/transcripts/{transcript_id}/fallback-history",
    response_model=FallbackHistoryListResponse,
    summary="Get fallback history for a transcript",
    description="Get per-attempt fallback history for a transcript",
)
async def get_fallback_history(
    media_asset_id: UUID,
    transcript_id: UUID,
    workspace_id: str = Depends(get_current_workspace_id),
    principal: AuthPrincipal = Depends(get_current_principal),
    sessions: sessionmaker[Session] = Depends(get_db_session),
    db: AsyncSession = Depends(get_db),
) -> FallbackHistoryListResponse:
    """Get fallback history for a transcript."""
    # Verify media asset exists and belongs to workspace
    media_asset = await db.get(MediaAsset, str(media_asset_id))
    if not media_asset or media_asset.workspace_id != workspace_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MediaAsset {media_asset_id} not found",
        )

    # Verify transcript exists and belongs to this media asset
    transcript = await db.get(Transcript, str(transcript_id))
    if not transcript:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transcript {transcript_id} not found",
        )
    if transcript.media_asset_id != str(media_asset_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transcript {transcript_id} not found for MediaAsset {media_asset_id}",
        )

    repo = TranscriptionRepository(sessions)
    items = repo.get_fallback_history(str(transcript_id))
    total = repo.count_fallback_history(str(transcript_id))

    history_responses = [FallbackHistoryResponse.model_validate(item) for item in items]

    return FallbackHistoryListResponse(
        items=history_responses,
        total=total,
        page=1,
        page_size=len(history_responses),
        total_pages=1,
        has_next=False,
        has_prev=False,
    )
