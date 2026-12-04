"""Scene detection workers. ProcessingJob is the authority for v1 deliveries."""

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from celery import Task, shared_task
from celery.exceptions import Reject
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.sql import ColumnElement

from app.core.config import get_settings
from app.db.job_repository import retry_identity
from app.db.models import MediaAsset, OutboxEvent, ProcessingJob, Scene, new_uuid, utc_now
from app.db.scene_rights import SceneRightsBlocked, check_scene_rights
from app.db.session import get_sync_session_factory
from app.db.workspace_auth import WorkspaceAuthorizationBlocked, check_job_workspace_owner
from app.schemas.scene import SceneDetectionRequest
from app.services.keyframe_extractor import create_keyframe_extractor
from app.services.keyframe_persistence import KeyframePublication, publication
from app.services.scene_detector import create_scene_detector
from app.services.storage_adapter import StorageAdapter, StorageConfig, create_storage_adapter

logger = logging.getLogger(__name__)
# The lease must exceed the configured detection + keyframe timeouts
# (defaults: 300 + 60 s = 360 s < 600 s).
LEASE = timedelta(minutes=10)
MAX_ATTEMPTS = 4
Progress = Callable[[int, str, int], None]
Prepared = list[tuple[Scene, MediaAsset | None]]


class ClaimUnavailable(Exception):
    """Another attempt owns this job. Redeliver rather than acknowledging the work."""


def _storage() -> StorageAdapter:
    settings = get_settings()
    return create_storage_adapter(
        StorageConfig(backend=settings.storage_backend, local_root=settings.storage_local_root)
    )


class InvalidSceneRange(ValueError):
    """Detector output contradicts the recorded original duration."""


def _prepare(
    media: MediaAsset,
    job_id: str,
    params: SceneDetectionRequest,
    progress: Progress,
    batch: KeyframePublication,
) -> Prepared:
    """Extraction is best effort. Publication failures abort the entire batch."""
    path = Path(batch.storage.get_file_path(media.storage_key))
    if not path.exists():
        raise FileNotFoundError(path)
    progress(0, "started", 0)
    boundaries = create_scene_detector().detect_scenes(
        path, threshold=params.threshold, min_duration_ms=params.min_scene_duration_ms
    )
    for boundary in boundaries:
        if not (0 <= boundary.start_ms < boundary.end_ms <= media.duration_ms):
            raise InvalidSceneRange("Invalid scene range for the recorded original duration")
    count = len(boundaries)
    progress(25, "detection_complete", count)
    extractor = create_keyframe_extractor() if params.extract_keyframes else None
    prepared: Prepared = []
    for i, boundary in enumerate(boundaries):
        keyframe = None
        if extractor is not None:
            progress(25 + 25 * i // count, "keyframes", count)
            try:
                frame = extractor.extract_keyframe_at_scene_middle(
                    path,
                    boundary.start_ms,
                    boundary.end_ms,
                    format=params.keyframe_format,
                    quality=params.keyframe_quality,
                )
            except Exception:
                logger.warning("Keyframe unavailable for job %s scene %d", job_id, i)
            else:
                keyframe = batch.stage(media, frame)
        scene = Scene(
            media_asset_id=media.id,
            detection_job_id=job_id,
            start_ms=boundary.start_ms,
            end_ms=boundary.end_ms,
            labels={},
        )
        prepared.append((scene, keyframe))
    progress(75, "saving_scenes", count)
    return prepared


def _save(db: Session, prepared: Prepared, batch: KeyframePublication) -> None:
    for scene, frame in prepared:
        if frame is None:
            db.add(scene)
        else:
            batch.attach(db, scene, frame)


def _receipt(job_id: str, count: int, replay: bool) -> dict[str, object]:
    return {"status": "succeeded", "job_id": job_id, "scenes_detected": count, "idempotent": replay}


def _locked_job(db: Session, job_id: str) -> ProcessingJob:
    # SQLite ignores FOR UPDATE. Its short write transaction serializes the same decision.
    if db.get_bind().dialect.name == "sqlite":
        db.execute(text("BEGIN IMMEDIATE"))
    job = db.get(ProcessingJob, job_id, with_for_update=True)
    if job is None or job.job_kind != "scene_detection":
        raise ValueError("Invalid scene job")
    return job


def _inputs(
    db: Session, job: ProcessingJob, event_id: str
) -> tuple[MediaAsset | None, SceneDetectionRequest, str | None]:
    event = db.get(OutboxEvent, event_id)
    if (
        event is None
        or event.aggregate_type != "processing_job"
        or event.aggregate_id != job.id
        or event.event_type != "job.dispatch"
    ):
        raise ValueError("Invalid scene dispatch event")
    payload = event.payload
    if (
        not isinstance(payload, dict)
        or type(payload.get("version")) is not int
        or payload["version"] != 1
        or payload.get("job_kind") != job.job_kind
        or not isinstance(payload.get("media_asset_id"), str)
        or not isinstance(payload.get("params"), dict)
        or payload["params"].keys() != SceneDetectionRequest.model_fields.keys()
    ):
        raise ValueError("Invalid scene dispatch payload")
    params = SceneDetectionRequest.model_validate(payload["params"], strict=True)
    predecessor = payload.get("failed_job_id")
    if predecessor is not None:
        if (
            not isinstance(predecessor, str)
            or job.identity_hash != sha256(retry_identity(predecessor).encode()).hexdigest()
        ):
            raise ValueError("Invalid scene retry lineage")
        prior = db.execute(
            select(OutboxEvent.payload)
            .join(ProcessingJob, ProcessingJob.id == OutboxEvent.aggregate_id)
            .where(
                ProcessingJob.id == predecessor,
                ProcessingJob.workspace_id == job.workspace_id,
                ProcessingJob.job_kind == "scene_detection",
                ProcessingJob.status == "failed",
                OutboxEvent.aggregate_type == "processing_job",
                OutboxEvent.event_type == "job.dispatch",
            )
        ).scalar_one_or_none()
        if prior is None or prior.get("media_asset_id") != payload["media_asset_id"]:
            raise ValueError("Invalid scene retry predecessor")
    media = db.get(MediaAsset, payload["media_asset_id"])
    if media is None:
        return None, params, predecessor
    if (
        media.asset_role != "original"
        or media.workspace_id != job.workspace_id
        or (job.source_video_id is not None and media.source_id != job.source_video_id)
    ):
        raise ValueError("Invalid media for scene job")
    db.expunge(media)  # Only scalar inputs are needed during analysis.
    return media, params, predecessor


def _consume(sessions: sessionmaker[Session], job_id: str, event_id: str) -> dict[str, object]:
    token = new_uuid()  # Never use the shared Celery task ID as an ownership token.
    with sessions.begin() as db:
        job = _locked_job(db, job_id)
        media, params, predecessor = _inputs(db, job, event_id)
        pg = db.get_bind().dialect.name == "postgresql"
        now = db.execute(select(func.clock_timestamp())).scalar_one() if pg else utc_now()
        if job.status == "succeeded":
            count = db.scalar(select(func.count(Scene.id)).where(Scene.detection_job_id == job_id))
            return _receipt(job_id, count or 0, True)
        if job.status not in {"queued", "running", "retrying"}:
            raise ValueError(f"Cannot execute scene job in state {job.status}")
        lease_until = job.lease_until
        if lease_until is not None and lease_until.tzinfo is None:
            lease_until = lease_until.replace(tzinfo=UTC)
        if lease_until is not None and lease_until > now:
            raise ClaimUnavailable
        exhausted = job.attempt_count >= MAX_ATTEMPTS
        denial = "scene_media_missing" if media is None else None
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
            job.error = {"code": denial or "scene_attempts_exhausted"}
            job.lease_owner = job.lease_until = None
        else:
            job.attempt_count += 1
            job.status, job.lease_owner, job.lease_until = "running", token, now + LEASE
            job.started_at = job.started_at or now
            job.current_stage, job.progress_percent, job.error = "started", 0, None
            attempt = job.attempt_count
    # Raise only after committing the terminal state for this validated dispatch.
    if media is None:
        raise ValueError("Scene job media asset not found")
    if denial == "rights_declaration_blocked":
        raise SceneRightsBlocked
    if denial == "workspace_authorization_blocked":
        raise WorkspaceAuthorizationBlocked("Workspace ownership is no longer active")
    if exhausted:
        raise RuntimeError("Scene detection attempt limit reached")

    def fenced(db: Session, *, renew: bool = False, **values: object) -> None:
        # Core DML must not synchronize a SQLite-naive lease against an aware clock.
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

    def progress(percent: int, stage: str, count: int) -> None:
        with sessions.begin() as db:
            fenced(db, current_stage=stage, progress_percent=percent, renew=True)

    try:
        with publication(sessions, _storage()) as batch:
            scenes = _prepare(media, job_id, params, progress, batch)
            with sessions.begin() as db:
                fenced(db, current_stage="authorizing", renew=True)
                current_job = db.get(ProcessingJob, job_id)
                if current_job is None:
                    raise ClaimUnavailable
                check_job_workspace_owner(db, current_job)
                fenced(
                    db,
                    status="succeeded",
                    progress_percent=100,
                    current_stage="complete",
                    completed_at=utc_now(),
                    lease_owner=None,
                    lease_until=None,
                )
                if predecessor is not None:
                    retired = db.scalars(
                        delete(Scene)
                        .where(
                            Scene.media_asset_id == media.id, Scene.detection_job_id == predecessor
                        )
                        .returning(Scene.keyframe_asset_id)
                    ).all()
                    for frame_id in set(retired):
                        if frame_id is not None:
                            batch.retire(db, media, frame_id)
                _save(db, scenes, batch)
        return _receipt(job_id, len(scenes), False)
    except ClaimUnavailable:
        raise
    except Exception as exc:
        invalid_range = isinstance(exc, InvalidSceneRange)
        authorization_blocked = isinstance(exc, WorkspaceAuthorizationBlocked)
        retry = not invalid_range and not authorization_blocked and attempt < MAX_ATTEMPTS
        with sessions.begin() as db:
            fenced(
                db,
                status="retrying" if retry else "failed",
                error={
                    "code": (
                        "workspace_authorization_blocked"
                        if authorization_blocked
                        else "invalid_scene_range" if invalid_range else "scene_detection_failed"
                    )
                },
                current_stage="failed",
                completed_at=None if retry else utc_now(),
                lease_owner=None,
                lease_until=None,
            )
        if retry:
            raise RetryAnalysis("Scene detection failed; retrying") from exc
        raise


class RetryAnalysis(Exception):
    """Durable attempt failed, with retry budget remaining."""


@shared_task(
    name="clipyantra.jobs.scene_detection.v1",
    bind=True,
    acks_late=True,
    reject_on_worker_lost=True,
    max_retries=None,
    default_retry_delay=60,
)
def scene_detection_v1(
    self: Task, *, job_id: str, event_id: str, version: int
) -> dict[str, object]:
    if type(version) is not int or version != 1 or not job_id or not event_id:
        raise ValueError("Invalid scene task envelope")
    try:
        return _consume(get_sync_session_factory(), job_id, event_id)
    except (ClaimUnavailable, RetryAnalysis, OperationalError) as exc:
        # Claim contention/outages do not consume the durable processing attempt budget.
        try:
            raise self.retry(exc=exc) from exc
        except Reject as publication_failure:
            # A retry message was not confirmed; keep the original delivery eligible.
            raise Reject("scene retry publication failed", requeue=True) from publication_failure


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def detect_scenes_task(
    self: Task,
    media_asset_id: str,
    threshold: float | None = None,
    min_duration_ms: int | None = None,
    extract_keyframes: bool = True,
    keyframe_format: Literal["jpeg", "png"] | None = None,
    keyframe_quality: int | None = None,
    replace_legacy: bool = False,
) -> dict[str, object]:
    """Legacy media-ID task cannot establish ownership; reject without media access."""
    raise WorkspaceAuthorizationBlocked("Legacy media-only scene processing is disabled")
