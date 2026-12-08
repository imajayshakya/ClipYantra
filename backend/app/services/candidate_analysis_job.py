"""Durable deterministic candidate proposal; AI evaluation is not performed here."""

import json
from datetime import UTC, datetime, timedelta
from hashlib import sha256

from celery import Task, shared_task
from celery.exceptions import Reject
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.sql import ColumnElement

from app.db.models import ClipCandidate, JobCheckpoint, MediaAsset, OutboxEvent, ProcessingJob, Scene, SourceRecord, Transcript, TranscriptSegment, new_uuid, utc_now
from app.db.scene_rights import SceneRightsBlocked, check_scene_rights
from app.db.session import get_sync_session_factory
from app.db.workspace_auth import WorkspaceAuthorizationBlocked, check_job_workspace_owner
from app.schemas.processing import ProcessingJobCreateRequest
from app.services.candidate_proposer import create_candidate_proposer

LEASE = timedelta(minutes=10)
MAX_ATTEMPTS = 4
STAGES = ("propose", "evaluate", "finalize")


class ClaimUnavailable(Exception):
    """Another worker owns an unexpired lease."""


class RetryAnalysis(Exception):
    """A durable attempt failed with retry budget remaining."""


def _receipt(job_id: str, count: int, replay: bool) -> dict[str, object]:
    return {"job_id": job_id, "status": "succeeded", "candidates_created": count, "evaluation_status": "skipped", "idempotent": replay}


def _locked_job(db: Session, job_id: str) -> ProcessingJob:
    if db.get_bind().dialect.name == "sqlite":
        db.execute(text("BEGIN IMMEDIATE"))
    job = db.get(ProcessingJob, job_id, with_for_update=True)
    if job is None or job.job_kind != "candidate_analysis":
        raise ValueError("Invalid candidate analysis job")
    return job


def _inputs(db: Session, job: ProcessingJob, event_id: str):
    event = db.get(OutboxEvent, event_id)
    if (event is None or event.aggregate_type != "processing_job" or event.aggregate_id != job.id or event.event_type != "job.dispatch"):
        raise ValueError("Invalid candidate dispatch event")
    payload = event.payload
    if (not isinstance(payload, dict) or type(payload.get("version")) is not int or payload["version"] != 1 or payload.get("job_kind") != job.job_kind or payload.get("source_video_id") != job.source_video_id or not isinstance(payload.get("params"), dict) or payload["params"].keys() != ProcessingJobCreateRequest.model_fields.keys()):
        raise ValueError("Invalid candidate dispatch payload")
    params = ProcessingJobCreateRequest.model_validate_json(json.dumps(payload["params"]), strict=True)
    if params.source_video_id != job.source_video_id:
        raise ValueError("Candidate source does not match job")
    if params.routing_override is not None:
        raise ValueError("Provider routing override requires an approved evaluation slice")
    if "priority" in payload and payload["priority"] != job.priority:
        raise ValueError("Candidate priority does not match job")
    predecessor = payload.get("failed_job_id")
    if predecessor is not None:
        identity = f"candidate-analysis-retry:v1:{predecessor}"
        if not isinstance(predecessor, str) or job.identity_hash != sha256(identity.encode()).hexdigest():
            raise ValueError("Invalid candidate retry lineage")
        prior = db.execute(
            select(OutboxEvent.payload, ProcessingJob.priority)
            .join(ProcessingJob, ProcessingJob.id == OutboxEvent.aggregate_id)
            .where(
                ProcessingJob.id == predecessor,
                ProcessingJob.workspace_id == job.workspace_id,
                ProcessingJob.submitted_by_user_id == job.submitted_by_user_id,
                ProcessingJob.job_kind == "candidate_analysis",
                ProcessingJob.status == "failed",
                OutboxEvent.aggregate_type == "processing_job",
                OutboxEvent.event_type == "job.dispatch",
            )
        ).one_or_none()
        if prior is None:
            raise ValueError("Invalid candidate retry predecessor")
        prior_payload, prior_priority = prior
        if (
            prior_payload.get("source_video_id") != job.source_video_id
            or prior_payload.get("params") != payload["params"]
            or prior_priority != job.priority
            or prior_payload.get("version") != 1
            or prior_payload.get("job_kind") != job.job_kind
        ):
            raise ValueError("Candidate retry does not preserve its predecessor configuration")
        ProcessingJobCreateRequest.model_validate_json(
            json.dumps(prior_payload["params"]), strict=True
        )
    source = db.get(SourceRecord, job.source_video_id)
    if source is None or source.workspace_id != job.workspace_id:
        return None, None, None, params
    media = db.get(MediaAsset, source.media_asset_id)
    if media is None or media.asset_role != "original" or media.workspace_id != job.workspace_id:
        return source, None, None, params
    transcript = db.scalar(select(Transcript).where(Transcript.source_id == source.id).order_by(Transcript.version.desc()).limit(1))
    for record in (source, media, transcript):
        if record is not None:
            db.expunge(record)
    return source, media, transcript, params


def _checkpoint(db: Session, job_id: str, stage_name: str, stage_index: int, status: str, payload: dict, error: dict | None = None) -> None:
    if status not in {"pending", "running", "succeeded", "failed", "skipped"}:
        raise ValueError("Invalid checkpoint state")
    checkpoint = db.scalar(select(JobCheckpoint).where(JobCheckpoint.job_id == job_id, JobCheckpoint.stage_name == stage_name))
    now = utc_now()
    values = {"stage_index": stage_index, "status": status, "payload": payload, "error": error, "completed_at": now if status in {"succeeded", "failed", "skipped"} else None}
    if checkpoint is None:
        db.add(JobCheckpoint(checkpoint_id=new_uuid(), job_id=job_id, stage_name=stage_name, **values))
    else:
        for key, value in values.items():
            setattr(checkpoint, key, value)
    db.flush()


def _consume(sessions: sessionmaker[Session], job_id: str, event_id: str) -> dict[str, object]:
    token = new_uuid()
    with sessions.begin() as db:
        job = _locked_job(db, job_id)
        source, media, transcript, params = _inputs(db, job, event_id)
        workspace_id, source_video_id = job.workspace_id, job.source_video_id
        pg = db.get_bind().dialect.name == "postgresql"
        now = db.execute(select(func.clock_timestamp())).scalar_one() if pg else utc_now()
        if job.status == "succeeded":
            count = db.scalar(select(func.count(ClipCandidate.candidate_id)).where(ClipCandidate.analysis_job_id == job_id))
            return _receipt(job_id, count or 0, True)
        if job.status not in {"queued", "running", "retrying"}:
            raise ValueError(f"Cannot execute candidate job in state {job.status}")
        lease_until = job.lease_until
        if lease_until is not None and lease_until.tzinfo is None:
            lease_until = lease_until.replace(tzinfo=UTC)
        if lease_until is not None and lease_until > now:
            raise ClaimUnavailable
        exhausted = job.attempt_count >= MAX_ATTEMPTS
        denial = None
        if source is None or media is None:
            denial = "candidate_source_missing"
        elif transcript is None or transcript.status != "completed":
            denial = "transcript_not_ready"
        try:
            check_job_workspace_owner(db, job)
        except WorkspaceAuthorizationBlocked:
            denial = "workspace_authorization_blocked"
        if denial is None:
            try:
                check_scene_rights(db, job.workspace_id, media.id)
            except SceneRightsBlocked:
                denial = "rights_declaration_blocked"
        if denial or exhausted:
            job.status, job.completed_at, job.current_stage = "failed", now, "failed"
            job.error = {"code": denial or "candidate_attempts_exhausted"}
            job.lease_owner = job.lease_until = None
        else:
            job.attempt_count += 1
            attempt = job.attempt_count
            job.status, job.lease_owner, job.lease_until = "running", token, now + LEASE
            job.started_at = job.started_at or now
            job.current_stage, job.progress_percent, job.error = "propose", 0, None
    if denial or exhausted:
        error_code = denial or "candidate_attempts_exhausted"
        if denial == "workspace_authorization_blocked":
            raise WorkspaceAuthorizationBlocked("Workspace ownership is no longer active")
        if denial == "rights_declaration_blocked":
            raise SceneRightsBlocked
        raise ValueError(error_code)

    def fenced(db: Session, *, renew: bool = False, **values: object) -> None:
        db.expire_all()
        clock: datetime | ColumnElement[datetime]
        if pg:
            clock = func.clock_timestamp()
            if renew:
                values["lease_until"] = clock + LEASE
        else:
            now = utc_now()
            clock = now
            if renew:
                values["lease_until"] = now + LEASE
        owned = db.scalar(update(ProcessingJob).where(ProcessingJob.id == job_id, ProcessingJob.lease_owner == token, ProcessingJob.status == "running", ProcessingJob.lease_until > clock).values(**values).returning(ProcessingJob.id))
        if owned is None:
            raise ClaimUnavailable

    try:
        with sessions.begin() as db:
            segments = db.scalars(select(TranscriptSegment).where(TranscriptSegment.transcript_id == transcript.id).order_by(TranscriptSegment.start_ms, TranscriptSegment.id)).all()
            scenes = db.scalars(select(Scene).where(Scene.media_asset_id == media.id).order_by(Scene.start_ms)).all()
            policy = params.duration_policy
            proposer = create_candidate_proposer(params.content_profile.value, min_duration_ms=int(policy.min_seconds * 1000) if policy.min_seconds else None, max_duration_ms=int(policy.max_seconds * 1000) if policy.max_seconds else None)
            proposals = [proposal for proposal in proposer.propose(transcript, list(segments), list(scenes), media.duration_ms) if proposer.validate_proposal(proposal, media.duration_ms)[0]]
            for index in (0, 1, 2):
                _checkpoint(db, job_id, STAGES[index], index, "pending", {})
            fenced(db, renew=True, current_stage="propose", progress_percent=10)
            _checkpoint(db, job_id, "propose", 0, "succeeded", {"proposal_count": len(proposals)})
        with sessions.begin() as db:
            fenced(db, renew=True, current_stage="evaluate", progress_percent=40)
            _checkpoint(db, job_id, "evaluate", 1, "skipped", {"reason": "deterministic_only", "provider_evaluation_performed": False, "evaluations_count": 0})
        with sessions.begin() as db:
            fenced(db, renew=True, current_stage="authorizing", progress_percent=90)
            current_job = db.get(ProcessingJob, job_id)
            if current_job is None:
                raise ClaimUnavailable
            check_job_workspace_owner(db, current_job)
            check_scene_rights(db, workspace_id, media.id)
            for proposal in proposals:
                db.add(ClipCandidate(candidate_id=new_uuid(), source_video_id=source_video_id, analysis_job_id=job_id, start_source_ms=proposal.start_source_ms, end_source_ms=proposal.end_source_ms, category=proposal.category, rationale=proposal.rationale, transcript_excerpt=proposal.transcript_excerpt, score_breakdown={"standalone": None, "context": None, "payoff": None}, provider_evaluations=[], status="discovered"))
            _checkpoint(db, job_id, "finalize", 2, "succeeded", {"candidates_created": len(proposals)})
            completed = utc_now()
            db.add(OutboxEvent(aggregate_id=job_id, event_type="job.completed", payload={"version": 1, "job_id": job_id, "source_video_id": source_video_id, "candidates_created": len(proposals), "evaluation_status": "skipped", "completed_at": completed.isoformat()}))
            fenced(db, status="succeeded", progress_percent=100, current_stage="complete", completed_at=completed, lease_owner=None, lease_until=None)
        return _receipt(job_id, len(proposals), False)
    except ClaimUnavailable:
        raise
    except Exception as exc:
        permanent = isinstance(exc, (ValueError, WorkspaceAuthorizationBlocked, SceneRightsBlocked))
        retry = not permanent and attempt < MAX_ATTEMPTS
        with sessions.begin() as db:
            fenced(db, status="retrying" if retry else "failed", current_stage="failed", completed_at=None if retry else utc_now(), error={"code": "candidate_analysis_retryable" if retry else "candidate_analysis_failed"}, lease_owner=None, lease_until=None)
            _checkpoint(db, job_id, "finalize", 2, "failed", {}, {"code": "candidate_analysis_retryable" if retry else "candidate_analysis_failed"})
        if retry:
            raise RetryAnalysis("Candidate analysis failed; retrying") from exc
        raise


@shared_task(name="clipyantra.jobs.candidate_analysis.v1", bind=True, acks_late=True, reject_on_worker_lost=True, max_retries=None, default_retry_delay=60)
def candidate_analysis_v1(self: Task, *, job_id: str, event_id: str, version: int) -> dict[str, object]:
    if type(version) is not int or version != 1 or not job_id or not event_id:
        raise ValueError("Invalid candidate task envelope")
    try:
        return _consume(get_sync_session_factory(), job_id, event_id)
    except (ClaimUnavailable, RetryAnalysis, OperationalError) as exc:
        try:
            raise self.retry(exc=exc) from exc
        except Reject as publication_failure:
            raise Reject("candidate retry publication failed", requeue=True) from publication_failure


@shared_task(bind=True, max_retries=0)
def candidate_analysis_job(self: Task, job_id: str) -> dict[str, object]:
    """A bare job ID cannot establish an authenticated, versioned dispatch."""
    raise ValueError("Versioned candidate dispatch envelope required")


@shared_task(bind=True, max_retries=0)
def candidate_analysis_retry_job(self: Task, job_id: str) -> dict[str, object]:
    """Retry reservation creates a successor; it never replays a bare failed job."""
    raise ValueError("Create an authorized successor job before dispatching a retry")
