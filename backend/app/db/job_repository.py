"""Durable reservation of authorized, versioned processing work."""

import json
from hashlib import sha256

from pydantic import ValidationError
from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import OutboxEvent, ProcessingJob, Scene, new_uuid
from app.db.scene_rights import check_scene_rights
from app.schemas.processing import ProcessingJobCreateRequest
from app.schemas.scene import SceneDetectionRequest, SceneDetectionStatusResponse, SceneRetryRequest
from app.schemas.transcription import TranscriptionRequest as TranscriptionRequestSchema
from app.schemas.transcription import TranscriptionRetryRequest

SUPPORTED_JOB_KINDS = frozenset({"scene_detection", "transcription", "candidate_analysis"})


def retry_identity(predecessor: str) -> str:
    return f"scene-retry:v1:{predecessor}"


def transcription_retry_identity(predecessor: str) -> str:
    return f"transcription-retry:v1:{predecessor}"


class RetryTargetNotFound(Exception):
    pass


class RetryConflict(Exception):
    pass


class JobRepositoryError(Exception):
    """Raised when job repository operations fail."""
    pass


class JobRepository:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    def reserve(
        self, workspace_id: str, job_kind: str, identity: str, *, submitted_by_user_id: str
    ) -> str:
        """Caller authorizes the workspace and supplies a canonical versioned identity."""
        return self._reserve(workspace_id, job_kind, identity, {}, submitted_by_user_id)

    def reserve_transcription(
        self,
        workspace_id: str,
        media_asset_id: str,
        request: TranscriptionRequestSchema,
        *,
        submitted_by_user_id: str,
    ) -> tuple[str, str]:
        from app.db.models import MediaAsset
        inputs = {"media_asset_id": media_asset_id, "params": request.model_dump(mode="json")}
        identity = json.dumps(
            {"transcription_version": 1, **inputs}, sort_keys=True, separators=(",", ":")
        )
        with self.sessions.begin() as db:
            if db.get_bind().dialect.name == "sqlite":
                db.execute(text("BEGIN IMMEDIATE"))
            # Verify media asset exists and belongs to workspace
            media = db.get(MediaAsset, media_asset_id)
            if media is None:
                raise ValueError("MediaAsset not found")
            if media.asset_role != "original" or media.workspace_id != workspace_id:
                raise ValueError("Invalid media for transcription job")
            check_scene_rights(db, workspace_id, media_asset_id)
            job_id = self._reserve_in(
                db, workspace_id, "transcription", identity, inputs, submitted_by_user_id,
                source_video_id=media.source_id
            )
        return job_id, sha256(identity.encode()).hexdigest()[:32]

    def reserve_transcription_retry(
        self,
        workspace_id: str,
        media_asset_id: str,
        request: TranscriptionRetryRequest,
        *,
        submitted_by_user_id: str,
    ) -> tuple[str, str]:
        predecessor = str(request.failed_job_id)
        identity = transcription_retry_identity(predecessor)
        with self.sessions.begin() as db:
            if db.get_bind().dialect.name == "sqlite":
                db.execute(text("BEGIN IMMEDIATE"))
            row = db.execute(
                select(ProcessingJob, OutboxEvent.payload)
                .join(OutboxEvent, OutboxEvent.aggregate_id == ProcessingJob.id)
                .where(
                    ProcessingJob.id == predecessor,
                    ProcessingJob.workspace_id == workspace_id,
                    ProcessingJob.submitted_by_user_id == submitted_by_user_id,
                    ProcessingJob.job_kind == "transcription",
                    OutboxEvent.event_type == "job.dispatch",
                    OutboxEvent.aggregate_type == "processing_job",
                )
                .with_for_update(of=ProcessingJob)
            ).one_or_none()
            if row is None or row[1].get("media_asset_id") != media_asset_id:
                raise RetryTargetNotFound
            from app.db.models import MediaAsset
            media = db.get(MediaAsset, media_asset_id)
            if media is None:
                raise ValueError("MediaAsset not found")
            if media.asset_role != "original" or media.workspace_id != workspace_id:
                raise ValueError("Invalid media for transcription job")
            check_scene_rights(db, workspace_id, media_asset_id)
            if row[0].status != "failed":
                raise RetryConflict("Only a failed transcription job can be retried")
            prior_params = row[1].get("params")
            if (
                not isinstance(prior_params, dict)
                or prior_params.keys() != TranscriptionRequestSchema.model_fields.keys()
            ):
                raise RetryConflict("The predecessor has no complete transcription configuration")
            try:
                TranscriptionRequestSchema.model_validate(prior_params, strict=True)
            except ValidationError:
                raise RetryConflict(
                    "The predecessor has an invalid transcription configuration"
                ) from None
            overrides = request.model_dump(exclude={"failed_job_id"}, exclude_none=True)
            effective_request = TranscriptionRequestSchema.model_validate(
                prior_params | overrides
            )
            effective = effective_request.model_dump(mode="json")
            inputs = {
                "media_asset_id": media_asset_id,
                "params": effective,
                "failed_job_id": predecessor,
            }
            job_id = self._reserve_in(
                db, workspace_id, "transcription", identity, inputs, submitted_by_user_id,
                source_video_id=media.source_id
            )
            stored: dict = db.execute(
                select(OutboxEvent.payload).where(
                    OutboxEvent.aggregate_id == job_id, OutboxEvent.event_type == "job.dispatch"
                )
            ).scalar_one()
            if stored.get("params") != effective or stored.get("failed_job_id") != predecessor:
                raise RetryConflict(
                    "The predecessor already has a differently configured successor"
                )
            return job_id, sha256(identity.encode()).hexdigest()[:32]

    def reserve_detection(
        self,
        workspace_id: str,
        media_asset_id: str,
        request: SceneDetectionRequest,
        *,
        submitted_by_user_id: str,
    ) -> tuple[str, str]:
        inputs = {"media_asset_id": media_asset_id, "params": request.model_dump(mode="json")}
        identity = json.dumps(
            {"detector_version": 1, **inputs}, sort_keys=True, separators=(",", ":")
        )
        with self.sessions.begin() as db:
            if db.get_bind().dialect.name == "sqlite":
                db.execute(text("BEGIN IMMEDIATE"))
            check_scene_rights(db, workspace_id, media_asset_id)
            job_id = self._reserve_in(
                db, workspace_id, "scene_detection", identity, inputs, submitted_by_user_id
            )
        return job_id, sha256(identity.encode()).hexdigest()[:32]

    def reserve_candidate_analysis(
        self,
        workspace_id: str,
        source_video_id: str,
        request: ProcessingJobCreateRequest,
        *,
        submitted_by_user_id: str,
        priority: int = 0,
    ) -> tuple[str, str]:
        """Reserve the complete frozen request, not a partial parameter marker."""

        request = ProcessingJobCreateRequest.model_validate(request)
        params = request.model_dump(mode="json")
        params["source_video_id"] = source_video_id
        inputs = {"source_video_id": source_video_id, "params": params}
        identity = json.dumps(
            {"candidate_analysis_version": 1, **inputs, "priority": priority},
            sort_keys=True,
            separators=(",", ":"),
        )

        with self.sessions.begin() as db:
            if db.get_bind().dialect.name == "sqlite":
                db.execute(text("BEGIN IMMEDIATE"))

            # Verify source exists and belongs to workspace
            from app.db.models import SourceRecord
            source = db.get(SourceRecord, source_video_id)
            if source is None:
                raise ValueError("SourceRecord not found")
            if source.workspace_id != workspace_id:
                raise ValueError("SourceRecord not found in workspace")

            # Check scene rights (required for processing)
            if source.media_asset_id:
                check_scene_rights(db, workspace_id, source.media_asset_id)

            job_id = self._reserve_in(
                db, workspace_id, "candidate_analysis", identity, inputs, submitted_by_user_id,
                source_video_id=source_video_id,
                priority=priority,
            )
        return job_id, sha256(identity.encode()).hexdigest()[:32]

    def reserve_candidate_analysis_retry(
        self,
        workspace_id: str,
        source_video_id: str,
        failed_job_id: str,
        *,
        submitted_by_user_id: str,
    ) -> tuple[str, str]:
        """Reserve a retry for a failed candidate analysis job."""
        predecessor = failed_job_id
        identity = f"candidate-analysis-retry:v1:{predecessor}"

        with self.sessions.begin() as db:
            if db.get_bind().dialect.name == "sqlite":
                db.execute(text("BEGIN IMMEDIATE"))

            # Verify the failed job
            row = db.execute(
                select(ProcessingJob, OutboxEvent.payload)
                .join(OutboxEvent, OutboxEvent.aggregate_id == ProcessingJob.id)
                .where(
                    ProcessingJob.id == predecessor,
                    ProcessingJob.workspace_id == workspace_id,
                    ProcessingJob.submitted_by_user_id == submitted_by_user_id,
                    ProcessingJob.job_kind == "candidate_analysis",
                    OutboxEvent.event_type == "job.dispatch",
                    OutboxEvent.aggregate_type == "processing_job",
                )
                .with_for_update(of=ProcessingJob)
            ).one_or_none()

            if row is None or row[1].get("source_video_id") != source_video_id:
                raise RetryTargetNotFound

            # Verify source still exists
            from app.db.models import SourceRecord
            source = db.get(SourceRecord, source_video_id)
            if source is None:
                raise ValueError("SourceRecord not found")
            if source.workspace_id != workspace_id:
                raise ValueError("SourceRecord not found in workspace")

            # Check scene rights
            if source.media_asset_id:
                check_scene_rights(db, workspace_id, source.media_asset_id)

            if row[0].status != "failed":
                raise RetryConflict("Only a failed candidate analysis job can be retried")

            prior_params = row[1].get("params")
            if (
                not isinstance(prior_params, dict)
                or prior_params.keys() != ProcessingJobCreateRequest.model_fields.keys()
            ):
                raise RetryConflict("The predecessor has no complete candidate configuration")
            try:
                ProcessingJobCreateRequest.model_validate_json(
                    json.dumps(prior_params), strict=True
                )
            except ValidationError:
                raise RetryConflict(
                    "The predecessor has an invalid candidate configuration"
                ) from None
            if prior_params["source_video_id"] != source_video_id:
                raise RetryConflict("The predecessor has inconsistent source identity")
            inputs = {
                "source_video_id": source_video_id,
                "params": prior_params,
                "failed_job_id": predecessor,
                "priority": row[0].priority,
            }

            job_id = self._reserve_in(
                db, workspace_id, "candidate_analysis", identity, inputs, submitted_by_user_id,
                source_video_id=source_video_id,
                priority=row[0].priority,
            )

            stored: dict = db.execute(
                select(OutboxEvent.payload).where(
                    OutboxEvent.aggregate_id == job_id, OutboxEvent.event_type == "job.dispatch"
                )
            ).scalar_one()
            if stored.get("params") != prior_params or stored.get("failed_job_id") != predecessor:
                raise RetryConflict(
                    "The predecessor already has a differently configured successor"
                )
            return job_id, sha256(identity.encode()).hexdigest()[:32]

    def reserve_retry(
        self,
        workspace_id: str,
        media_asset_id: str,
        request: SceneRetryRequest,
        *,
        submitted_by_user_id: str,
    ) -> tuple[str, str]:
        predecessor = str(request.failed_job_id)
        identity = retry_identity(predecessor)
        with self.sessions.begin() as db:
            if db.get_bind().dialect.name == "sqlite":
                db.execute(text("BEGIN IMMEDIATE"))
            row = db.execute(
                select(ProcessingJob, OutboxEvent.payload)
                .join(OutboxEvent, OutboxEvent.aggregate_id == ProcessingJob.id)
                .where(
                    ProcessingJob.id == predecessor,
                    ProcessingJob.workspace_id == workspace_id,
                    ProcessingJob.submitted_by_user_id == submitted_by_user_id,
                    ProcessingJob.job_kind == "scene_detection",
                    OutboxEvent.event_type == "job.dispatch",
                    OutboxEvent.aggregate_type == "processing_job",
                )
                .with_for_update(of=ProcessingJob)
            ).one_or_none()
            if row is None or row[1].get("media_asset_id") != media_asset_id:
                raise RetryTargetNotFound
            check_scene_rights(db, workspace_id, media_asset_id)
            if row[0].status != "failed":
                raise RetryConflict("Only a failed detection job can be retried")
            prior_params = row[1].get("params")
            if (
                not isinstance(prior_params, dict)
                or prior_params.keys() != SceneDetectionRequest.model_fields.keys()
            ):
                raise RetryConflict("The predecessor has no complete detection configuration")
            try:
                SceneDetectionRequest.model_validate(prior_params, strict=True)
            except ValidationError:
                raise RetryConflict(
                    "The predecessor has an invalid detection configuration"
                ) from None
            overrides = request.model_dump(exclude={"failed_job_id"}, exclude_none=True)
            effective = SceneDetectionRequest.model_validate(prior_params | overrides).model_dump(
                mode="json"
            )
            inputs = {
                "media_asset_id": media_asset_id,
                "params": effective,
                "failed_job_id": predecessor,
            }
            job_id = self._reserve_in(
                db, workspace_id, "scene_detection", identity, inputs, submitted_by_user_id
            )
            stored: dict = db.execute(
                select(OutboxEvent.payload).where(
                    OutboxEvent.aggregate_id == job_id, OutboxEvent.event_type == "job.dispatch"
                )
            ).scalar_one()
            if stored.get("params") != effective or stored.get("failed_job_id") != predecessor:
                raise RetryConflict(
                    "The predecessor already has a differently configured successor"
                )
            return job_id, sha256(identity.encode()).hexdigest()[:32]

    def has_durable_job(self, job_id: str) -> bool:
        with self.sessions() as db:
            return db.scalar(select(ProcessingJob.id).where(ProcessingJob.id == job_id)) is not None

    def detection_status(
        self, workspace_id: str, media_asset_id: str, job_id: str, *, submitted_by_user_id: str
    ) -> SceneDetectionStatusResponse | None:
        with self.sessions() as db:
            row = db.execute(
                select(ProcessingJob, OutboxEvent.payload)
                .join(OutboxEvent, OutboxEvent.aggregate_id == ProcessingJob.id)
                .where(
                    ProcessingJob.id == job_id,
                    ProcessingJob.workspace_id == workspace_id,
                    ProcessingJob.submitted_by_user_id == submitted_by_user_id,
                    ProcessingJob.job_kind == "scene_detection",
                    OutboxEvent.event_type == "job.dispatch",
                )
            ).first()
            if row is None or row[1].get("media_asset_id") != media_asset_id:
                return None
            job = row[0]
            count = db.scalar(
                select(func.count(Scene.id)).where(
                    Scene.detection_job_id == job_id, Scene.media_asset_id == media_asset_id
                )
            )
            return SceneDetectionStatusResponse.model_validate(
                {
                    "job_id": job.id,
                    "status": "queued" if job.status == "retrying" else job.status,
                    "progress": (job.progress_percent or 0) / 100,
                    "scenes_detected": count or 0,
                    "error": "Scene detection failed" if job.status == "failed" else None,
                }
            )

    def _reserve(
        self,
        workspace_id: str,
        job_kind: str,
        identity: str,
        inputs: dict,
        submitted_by_user_id: str,
    ) -> str:
        with self.sessions.begin() as db:
            return self._reserve_in(
                db, workspace_id, job_kind, identity, inputs, submitted_by_user_id
            )

    @staticmethod
    def _reserve_in(
        db: Session,
        workspace_id: str,
        job_kind: str,
        identity: str,
        inputs: dict,
        submitted_by_user_id: str,
        *,
        source_video_id: str | None = None,
        priority: int = 0,
    ) -> str:
        if not workspace_id.strip() or len(workspace_id) > 36 or not identity.strip():
            raise ValueError("workspace and versioned identity required")
        if job_kind not in SUPPORTED_JOB_KINDS:
            raise ValueError("unsupported job kind")
        if not -100 <= priority <= 100:
            raise ValueError("priority must be between -100 and 100")
        key = {
            "workspace_id": workspace_id,
            "job_kind": job_kind,
            "identity_hash": sha256(identity.encode()).hexdigest(),
        }
        dialect = db.get_bind().dialect.name
        if dialect not in {"postgresql", "sqlite"}:
            raise ValueError("unsupported job database")
        stmt = (
            pg_insert(ProcessingJob).on_conflict_do_nothing(index_elements=list(key))
            if dialect == "postgresql"
            else sqlite_insert(ProcessingJob).on_conflict_do_nothing(index_elements=list(key))
        )
        job_id = db.scalar(
            stmt.values(id=new_uuid(), submitted_by_user_id=submitted_by_user_id, source_video_id=source_video_id, priority=priority, **key).returning(
                ProcessingJob.id
            )
        )
        if job_id is None:
            return db.execute(select(ProcessingJob.id).filter_by(**key)).scalar_one()
        db.add(
            OutboxEvent(aggregate_id=job_id, payload={"version": 1, "job_kind": job_kind, **inputs})
        )
        db.flush()
        return job_id
