"""Durable candidate analysis with AI evaluation stage."""

import json
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import List, Optional

from celery import Task, shared_task
from celery.exceptions import Reject
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.sql import ColumnElement

from app.db.models import ClipCandidate, JobCheckpoint, MediaAsset, ModelEvaluation, OutboxEvent, ProcessingJob, Scene, SourceRecord, Transcript, TranscriptSegment, new_uuid, utc_now
from app.db.scene_rights import SceneRightsBlocked, check_scene_rights
from app.db.session import get_sync_session_factory
from app.db.workspace_auth import WorkspaceAuthorizationBlocked, check_job_workspace_owner
from app.providers.base import EvaluationRequest, KeyframeInput
from app.providers.registry import get_provider_registry
from app.schemas.processing import ProcessingJobCreateRequest
from app.services.candidate_proposer import create_candidate_proposer, ProposalCandidate

LEASE = timedelta(minutes=10)
MAX_ATTEMPTS = 4
STAGES = ("propose", "evaluate", "finalize")


class ClaimUnavailable(Exception):
    """Another worker owns an unexpired lease."""


class RetryAnalysis(Exception):
    """A durable attempt failed with retry budget remaining."""


def _receipt(job_id: str, count: int, replay: bool, evaluation_status: str = "skipped") -> dict[str, object]:
    return {"job_id": job_id, "status": "succeeded", "candidates_created": count, "evaluation_status": evaluation_status, "idempotent": replay}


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


async def _evaluate_candidates(
    proposals: List[ProposalCandidate],
    transcript: Transcript,
    media: MediaAsset,
    params,
    source_video_id: str,
    job_id: str,
    sessions: sessionmaker[Session],
) -> List[dict]:
    """
    Evaluate candidate proposals using configured AI provider.

    Returns list of evaluation dicts matching ModelEvaluation schema.
    """
    # Get provider registry
    registry = get_provider_registry()

    # Determine provider - use default or from params
    provider_id = params.routing_override or registry._default_eval_provider_id
    if not provider_id:
        # No provider configured - skip evaluation
        return []

    provider = registry.get(provider_id)

    # Validate capabilities
    # We'll validate per-request since keyframes vary

    evaluations = []
    for proposal in proposals:
        try:
            # Build evaluation request
            # Extract transcript excerpt for this window
            segment_excerpt = proposal.transcript_excerpt

            # Get keyframes for this time window
            with sessions() as session:
                keyframes = _get_keyframes_for_window(session, media.id, proposal.start_source_ms, proposal.end_source_ms)

            # Map ContentProfile to evaluation content profile
            profile_map = {
                "podcast_interview": "podcast",
                "educational_technical": "educational",
                "gaming": "gaming",
                "entertainment_funny": "entertainment",
            }
            eval_profile = profile_map.get(params.content_profile.value, "general")

            request = EvaluationRequest(
                            candidate_id=proposal.candidate_id or f"temp-{proposal.start_source_ms}",
                transcript=segment_excerpt,
                keyframes=keyframes,
                content_profile=eval_profile,
                source_video_duration=media.duration_ms / 1000.0,
                source_video_id=source_video_id,
            )

            # Validate provider capabilities
            registry.validate_capabilities(provider_id, request)

            # Evaluate
            import time
            start_time = time.perf_counter()
            result = await provider.evaluate(request)
            latency_ms = int((time.perf_counter() - start_time) * 1000)

            # Calculate cost estimate
            cap = provider.capability
            cost_estimate = (
                (result.input_tokens / 1_000_000) * cap.cost_per_1m_input_usd +
                (result.output_tokens / 1_000_000) * cap.cost_per_1m_output_usd
            ) if cap.cost_per_1m_input_usd > 0 or cap.cost_per_1m_output_usd > 0 else None

            # Build evaluation record
            eval_record = {
                "candidate_id": proposal.candidate_id if hasattr(proposal, 'candidate_id') else None,  # Will be set after candidate created
                "provider": provider_id,
                "model": provider.capability.model_id,
                "prompt_version": "v1.0",
                "rubric_scores": result.scores.model_dump(),
                "raw_output_ref": None,  # Could store raw response in object storage
                "latency_ms": latency_ms,
                "cost_estimate_usd": cost_estimate,
                "tokens_input": result.input_tokens,
                "tokens_output": result.output_tokens,
            }
            evaluations.append((proposal, eval_record))

        except Exception as e:
            # Log error and continue with other candidates
            # Store failed evaluation (without error field which doesn't exist in ModelEvaluation)
            import logging
            logging.getLogger(__name__).warning("Evaluation failed for candidate: %s", str(e))
            eval_record = {
                "candidate_id": proposal.candidate_id if hasattr(proposal, 'candidate_id') else None,
                "provider": provider_id,
                "model": provider.capability.model_id,
                "prompt_version": "v1.0",
                "rubric_scores": {},
                "raw_output_ref": None,
                "latency_ms": 0,
                "cost_estimate_usd": None,
                "tokens_input": 0,
                "tokens_output": 0,
            }
            evaluations.append((proposal, eval_record))

    return evaluations


def _get_keyframes_for_window(db: Session, media_id: str, start_ms: int, end_ms: int) -> List[KeyframeInput]:
    """Get keyframes within the candidate time window (max 5)."""
    from app.db.models import Scene

    # Get scenes in this window
    scenes = db.scalars(
        select(Scene)
        .where(Scene.media_asset_id == media_id)
        .where(Scene.start_ms < end_ms)
        .where(Scene.end_ms > start_ms)
        .order_by(Scene.start_ms)
    ).all()

    keyframes = []
    for scene in scenes[:5]:
        if scene.keyframe_ref:
            # Convert to KeyframeInput
            # Scene.keyframe_ref should be a storage URI
            keyframes.append(KeyframeInput(
                uri=scene.keyframe_ref,
                mime_type="image/jpeg",
                timestamp_ms=scene.start_ms,
            ))

    return keyframes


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
        # Stage 1: Propose candidates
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

        # Stage 2: Evaluate candidates with AI provider (if available)
        evaluation_status = "skipped"
        evaluations_count = 0
        eval_results = []

        # Check if provider is available
        registry = get_provider_registry()
        provider_id = params.routing_override or registry._default_eval_provider_id

        if provider_id and provider_id in registry._eval_providers:
            # Use asyncio to run async evaluation
            import asyncio
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                eval_results = loop.run_until_complete(
                    _evaluate_candidates(proposals, transcript, media, params, source_video_id, job_id, sessions)
                )
                evaluation_status = "completed" if eval_results else "failed"
                evaluations_count = len(eval_results)
            finally:
                loop.close()
        else:
            # No provider configured - skip evaluation
            with sessions.begin() as db:
                fenced(db, renew=True, current_stage="evaluate", progress_percent=50)
                _checkpoint(db, job_id, "evaluate", 1, "skipped", {"reason": "no_provider_configured", "provider_evaluation_performed": False, "evaluations_count": 0})

        # Record evaluation checkpoint
        if eval_results:
            with sessions.begin() as db:
                fenced(db, renew=True, current_stage="evaluate", progress_percent=50)
                _checkpoint(db, job_id, "evaluate", 1, "succeeded", {"reason": "provider_evaluation_performed", "provider_evaluation_performed": True, "evaluations_count": evaluations_count})
        elif evaluation_status == "skipped":
            pass  # Already recorded above
        else:
            with sessions.begin() as db:
                fenced(db, renew=True, current_stage="evaluate", progress_percent=50)
                _checkpoint(db, job_id, "evaluate", 1, "failed", {"reason": "evaluation_failed", "provider_evaluation_performed": False, "evaluations_count": evaluations_count})

        # Stage 3: Finalize - create candidates with evaluations
        with sessions.begin() as db:
            fenced(db, renew=True, current_stage="authorizing", progress_percent=90)
            current_job = db.get(ProcessingJob, job_id)
            if current_job is None:
                raise ClaimUnavailable
            check_job_workspace_owner(db, current_job)
            check_scene_rights(db, workspace_id, media.id)

            # Create candidates and evaluations
            for proposal, eval_record in eval_results:
                # Create candidate
                candidate = ClipCandidate(
                    candidate_id=new_uuid(),
                    source_video_id=source_video_id,
                    analysis_job_id=job_id,
                    start_source_ms=proposal.start_source_ms,
                    end_source_ms=proposal.end_source_ms,
                    category=proposal.category,
                    rationale=proposal.rationale,
                    transcript_excerpt=proposal.transcript_excerpt,
                    score_breakdown={"standalone": None, "context": None, "payoff": None},
                    provider_evaluations=[],
                    status="discovered"
                )
                db.add(candidate)
                db.flush()

                # Create ModelEvaluation record
                eval_record["candidate_id"] = candidate.candidate_id
                model_eval = ModelEvaluation(
                    evaluation_id=new_uuid(),
                    **eval_record
                )
                db.add(model_eval)

                # Update candidate with evaluation reference
                candidate.provider_evaluations = [{"evaluation_id": model_eval.evaluation_id, "provider": eval_record["provider"], "model": eval_record["model"]}]

            # For proposals without evaluations (if provider failed or not available)
            if not eval_results and proposals:
                for proposal in proposals:
                    db.add(ClipCandidate(
                        candidate_id=new_uuid(),
                        source_video_id=source_video_id,
                        analysis_job_id=job_id,
                        start_source_ms=proposal.start_source_ms,
                        end_source_ms=proposal.end_source_ms,
                        category=proposal.category,
                        rationale=proposal.rationale,
                        transcript_excerpt=proposal.transcript_excerpt,
                        score_breakdown={"standalone": None, "context": None, "payoff": None},
                        provider_evaluations=[],
                        status="discovered"
                    ))

            _checkpoint(db, job_id, "finalize", 2, "succeeded", {"candidates_created": len(proposals)})
            completed = utc_now()
            db.add(OutboxEvent(aggregate_id=job_id, event_type="job.completed", payload={"version": 1, "job_id": job_id, "source_video_id": source_video_id, "candidates_created": len(proposals), "evaluation_status": evaluation_status, "completed_at": completed.isoformat()}))
            fenced(db, status="succeeded", progress_percent=100, current_stage="complete", completed_at=completed, lease_owner=None, lease_until=None)

        return _receipt(job_id, len(proposals), False, evaluation_status)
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
