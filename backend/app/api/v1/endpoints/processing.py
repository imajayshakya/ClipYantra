"""Frozen PROC-001 processing and candidate endpoints."""

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_current_principal, get_current_workspace_id, get_db_session
from app.db.job_repository import JobRepository
from app.db.models import ClipCandidate, OutboxEvent, ProcessingJob, SourceRecord, Transcript
from app.db.scene_rights import SceneRightsBlocked, check_scene_rights
from app.schemas.processing import CandidateListResponse, CandidateResponse, ErrorResponse, JobEvent, JobEventsResponse, ProcessingJobCreateRequest, ProcessingJobResponse, ProviderEvaluation, ScoreBreakdown
from app.services.auth import AuthPrincipal

router = APIRouter(prefix="/sources", tags=["processing"])
jobs_router = APIRouter(prefix="/jobs", tags=["processing-jobs"])


def _error(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content=ErrorResponse(code=code, message=message, request_id=str(uuid4())).model_dump(mode="json"))


def _candidate_response(candidate: ClipCandidate) -> CandidateResponse:
    scores = candidate.score_breakdown or {}
    return CandidateResponse(
        candidate_id=candidate.candidate_id,
        source_video_id=candidate.source_video_id,
        start_source_ms=candidate.start_source_ms,
        end_source_ms=candidate.end_source_ms,
        category=candidate.category,
        status=candidate.status,
        score_breakdown=ScoreBreakdown(standalone=scores.get("standalone"), context=scores.get("context"), payoff=scores.get("payoff")),
        rationale=candidate.rationale,
        transcript_excerpt=candidate.transcript_excerpt,
        provider_evaluations=[ProviderEvaluation.model_validate(item) for item in candidate.provider_evaluations or []],
    )


def _job_response(job: ProcessingJob) -> ProcessingJobResponse:
    return ProcessingJobResponse(
        job_id=job.id,
        source_video_id=job.source_video_id or "",
        status=job.status,
        progress_percent=job.progress_percent,
        current_stage=job.current_stage,
        started_at=job.started_at,
        completed_at=job.completed_at,
        error=job.error,
        status_url=f"/api/v1/jobs/{job.id}",
        events_url=f"/api/v1/jobs/{job.id}/events",
    )


def _job(db: Session, job_id: str, workspace_id: str) -> ProcessingJob | None:
    job = db.get(ProcessingJob, job_id)
    if job is None or job.workspace_id != workspace_id or job.job_kind != "candidate_analysis":
        return None
    return job


@router.post("/{source_id}/process", response_model=ProcessingJobResponse, status_code=status.HTTP_202_ACCEPTED)
def start_processing(
    source_id: str,
    request: ProcessingJobCreateRequest,
    sessions: Annotated[sessionmaker[Session], Depends(get_db_session)],
    principal: Annotated[AuthPrincipal, Depends(get_current_principal)],
    workspace_id: Annotated[str, Depends(get_current_workspace_id)],
):
    if request.source_video_id != source_id:
        return _error(422, "SOURCE_ID_MISMATCH", "The body source_video_id must match the path source ID")
    if request.routing_override is not None:
        return _error(422, "ROUTING_OVERRIDE_UNAVAILABLE", "Provider routing override requires an approved evaluation slice")
    with sessions() as db:
        source = db.get(SourceRecord, source_id)
        if source is None or source.workspace_id != workspace_id:
            return _error(404, "SOURCE_NOT_FOUND", "Source video not found")
        try:
            check_scene_rights(db, workspace_id, source.media_asset_id)
        except SceneRightsBlocked:
            return _error(403, "RIGHTS_DECLARATION_BLOCKED", "An eligible rights declaration is required")
        transcript = db.scalar(select(Transcript).where(Transcript.source_id == source_id).order_by(Transcript.version.desc()).limit(1))
        if transcript is None or transcript.status != "completed":
            return _error(409, "TRANSCRIPT_REQUIRED", "A completed transcript is required")
    try:
        job_id, _ = JobRepository(sessions).reserve_candidate_analysis(
            workspace_id=workspace_id,
            source_video_id=source_id,
            request=request,
            submitted_by_user_id=principal.user_id,
            priority=0,
        )
    except ValueError:
        return _error(404, "SOURCE_NOT_FOUND", "Source video not found")
    except SceneRightsBlocked:
        return _error(403, "RIGHTS_DECLARATION_BLOCKED", "An eligible rights declaration is required")
    with sessions() as db:
        return _job_response(_job(db, job_id, workspace_id))


@router.get("/{source_id}/candidates", response_model=CandidateListResponse)
def list_candidates(
    source_id: str,
    sessions: Annotated[sessionmaker[Session], Depends(get_db_session)],
    workspace_id: Annotated[str, Depends(get_current_workspace_id)],
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    with sessions() as db:
        source = db.get(SourceRecord, source_id)
        if source is None or source.workspace_id != workspace_id:
            return _error(404, "SOURCE_NOT_FOUND", "Source video not found")
        query = select(ClipCandidate).where(ClipCandidate.source_video_id == source_id)
        if cursor is not None:
            cursor_row = db.get(ClipCandidate, cursor)
            if cursor_row is None or cursor_row.source_video_id != source_id:
                return _error(422, "INVALID_CURSOR", "The candidate cursor is invalid")
            query = query.where(
                or_(
                    ClipCandidate.created_at > cursor_row.created_at,
                    (ClipCandidate.created_at == cursor_row.created_at) & (ClipCandidate.candidate_id > cursor_row.candidate_id),
                )
            )
        candidates = db.scalars(query.order_by(ClipCandidate.created_at, ClipCandidate.candidate_id).limit(limit + 1)).all()
        total = db.scalar(select(func.count(ClipCandidate.candidate_id)).where(ClipCandidate.source_video_id == source_id)) or 0
        next_cursor = candidates[limit - 1].candidate_id if len(candidates) > limit else None
        return CandidateListResponse(items=[_candidate_response(candidate) for candidate in candidates[:limit]], total=total, next_cursor=next_cursor)


@jobs_router.get("/{job_id}", response_model=ProcessingJobResponse)
def get_job(
    job_id: str,
    sessions: Annotated[sessionmaker[Session], Depends(get_db_session)],
    workspace_id: Annotated[str, Depends(get_current_workspace_id)],
):
    with sessions() as db:
        job = _job(db, job_id, workspace_id)
        if job is None:
            return _error(404, "JOB_NOT_FOUND", "Processing job not found")
        return _job_response(job)


@jobs_router.get("/{job_id}/events", response_model=JobEventsResponse)
def get_job_events(
    job_id: str,
    sessions: Annotated[sessionmaker[Session], Depends(get_db_session)],
    workspace_id: Annotated[str, Depends(get_current_workspace_id)],
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    with sessions() as db:
        if _job(db, job_id, workspace_id) is None:
            return _error(404, "JOB_NOT_FOUND", "Processing job not found")
        query = select(OutboxEvent).where(OutboxEvent.aggregate_id == job_id)
        if cursor is not None:
            cursor_event = db.get(OutboxEvent, cursor)
            if cursor_event is None or cursor_event.aggregate_id != job_id:
                return _error(422, "INVALID_CURSOR", "The event cursor is invalid")
            query = query.where(
                or_(
                    OutboxEvent.created_at > cursor_event.created_at,
                    (OutboxEvent.created_at == cursor_event.created_at) & (OutboxEvent.event_id > cursor_event.event_id),
                )
            )
        events = db.scalars(query.order_by(OutboxEvent.created_at, OutboxEvent.event_id).limit(limit + 1)).all()
        total = db.scalar(select(func.count(OutboxEvent.event_id)).where(OutboxEvent.aggregate_id == job_id)) or 0
        return JobEventsResponse(items=[JobEvent(event_id=event.event_id, job_id=event.aggregate_id, event_type=event.event_type, payload=event.payload, created_at=event.created_at) for event in events[:limit]], total=total, next_cursor=events[limit - 1].event_id if len(events) > limit else None)
