"""ING-001/ING-002/ING-004 SQLAlchemy source/upload/media/scene entities."""

from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy import (
    JSON,
    BigInteger,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    PrimaryKeyConstraint,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class WorkspaceMember(Base):
    __tablename__ = "workspace_members"
    __table_args__ = (
        UniqueConstraint("workspace_id", "user_id", name="uq_workspace_member"),
        sa.CheckConstraint("role IN ('owner', 'member')", name="ck_workspace_member_role"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(16), default="owner", nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class SourceRecord(Base):
    __tablename__ = "source_videos"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id",
            "checksum",
            name="uq_source_videos_workspace_checksum",
        ),
        Index("ix_source_videos_workspace_status", "workspace_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="created")
    checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)
    original_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payload_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    validation_job_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    completion_idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    media_asset_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True
    )
    transcription_job_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    rights: Mapped["SourceRights"] = relationship(
        back_populates="source",
        cascade="all, delete-orphan",
        uselist=False,
    )
    upload_sessions: Mapped[list["UploadSession"]] = relationship(
        back_populates="source",
        cascade="all, delete-orphan",
    )
    media_asset: Mapped["MediaAsset"] = relationship(
        back_populates="source",
        uselist=False,
        foreign_keys="SourceRecord.media_asset_id",
    )
    transcripts: Mapped[list["Transcript"]] = relationship(
        back_populates="source",
        cascade="all, delete-orphan",
    )
    drafts: Mapped[list["Draft"]] = relationship(
        back_populates="source_video",
        cascade="all, delete-orphan",
    )


class Transcript(Base):
    __tablename__ = "transcripts"
    __table_args__ = (
        Index("ix_transcripts_source", "source_id"),
        Index("ix_transcripts_media_asset", "media_asset_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    source_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("source_videos.id", ondelete="CASCADE"),
        nullable=False,
    )
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    media_asset_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("media_assets.id", ondelete="CASCADE"),
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    language: Mapped[str] = mapped_column(String(10), nullable=False)
    full_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    validation_error: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    primary_provider: Mapped[str | None] = mapped_column(String(32), nullable=True)
    fallback_used: Mapped[bool] = mapped_column(default=False, nullable=False)
    fallback_provider: Mapped[str | None] = mapped_column(String(32), nullable=True)
    fallback_chain: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    source: Mapped["SourceRecord"] = relationship(back_populates="transcripts")
    segments: Mapped[list["TranscriptSegment"]] = relationship(
        back_populates="transcript",
        cascade="all, delete-orphan",
        order_by="TranscriptSegment.start_ms",
    )


class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"
    __table_args__ = (
        Index("ix_transcript_segments_transcript", "transcript_id"),
        Index("ix_transcript_segments_timerange", "start_ms", "end_ms"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    transcript_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transcripts.id", ondelete="CASCADE"),
        nullable=False,
    )
    start_ms: Mapped[int] = mapped_column(BigInteger, nullable=False)
    end_ms: Mapped[int] = mapped_column(BigInteger, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    speaker: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confidence: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    word_alignments: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    transcript: Mapped["Transcript"] = relationship(back_populates="segments")


class SourceRights(Base):
    __tablename__ = "source_rights"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    source_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("source_videos.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    rights_declaration: Mapped[str] = mapped_column(String(32), nullable=False)
    rights_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    provenance: Mapped[str] = mapped_column(String(32), nullable=False, default="local_upload")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    source: Mapped["SourceRecord"] = relationship(back_populates="rights")


class UploadSession(Base):
    __tablename__ = "upload_sessions"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id",
            "idempotency_key",
            name="uq_upload_sessions_workspace_idempotency",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    source_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("source_videos.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_upload")
    storage_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payload_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    source: Mapped["SourceRecord"] = relationship(back_populates="upload_sessions")


class MediaAsset(Base):
    __tablename__ = "media_assets"
    __table_args__ = (
        Index("ix_media_assets_source", "source_id"),
        Index("uq_media_assets_original_source", "source_id", unique=True, postgresql_where=sa.text("asset_role = 'original'")),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    source_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("source_videos.id", ondelete="CASCADE"),
        nullable=False,
    )
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    storage_key: Mapped[str] = mapped_column(Text, nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    container: Mapped[str] = mapped_column(String(32), nullable=False)
    video_codec: Mapped[str] = mapped_column(String(32), nullable=False)
    audio_codec: Mapped[str | None] = mapped_column(String(32), nullable=True)
    duration_ms: Mapped[int] = mapped_column(BigInteger, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    bitrate: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    fps: Mapped[float | None] = mapped_column(Numeric(6, 3), nullable=True)
    audio_channels: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sample_rate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    validation_error: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    asset_role: Mapped[str] = mapped_column(String(16), nullable=False, default="original")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    source: Mapped["SourceRecord"] = relationship(
        foreign_keys="MediaAsset.source_id",
    )

    scenes: Mapped[list["Scene"]] = relationship(
        foreign_keys="Scene.media_asset_id",
        back_populates="media_asset",
        cascade="all, delete-orphan",
        order_by="Scene.start_ms",
    )


class Scene(Base):
    __tablename__ = "scenes"
    __table_args__ = (
        Index("ix_scenes_media_asset", "media_asset_id"),
        Index("ix_scenes_time_range", "media_asset_id", "start_ms", "end_ms"),
        Index("ix_scenes_detection_job", "detection_job_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    media_asset_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("media_assets.id", ondelete="CASCADE"),
        nullable=False,
    )
    start_ms: Mapped[int] = mapped_column(BigInteger, nullable=False)
    end_ms: Mapped[int] = mapped_column(BigInteger, nullable=False)
    keyframe_asset_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("media_assets.id", ondelete="SET NULL"),
        nullable=True,
    )
    labels: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    detection_job_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    media_asset: Mapped["MediaAsset"] = relationship(
        foreign_keys=[media_asset_id],
        back_populates="scenes",
    )
    keyframe_asset: Mapped["MediaAsset | None"] = relationship(
        foreign_keys=[keyframe_asset_id],
    )


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id",
            "job_kind",
            "identity_hash",
            name="uq_job_identity",
        ),
        Index("ix_processing_jobs_workspace_kind", "workspace_id", "job_kind"),
        Index("ix_processing_jobs_state_owner", "status", "submitted_by_user_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id"), nullable=False
    )
    submitted_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True
    )
    job_kind: Mapped[str] = mapped_column(String(64), nullable=False)
    identity_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    source_video_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("source_videos.id"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued")
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    current_stage: Mapped[str | None] = mapped_column(String(64), nullable=True)
    progress_percent: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    lease_owner: Mapped[str | None] = mapped_column(String(128), nullable=True)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    outbox_events: Mapped[list["OutboxEvent"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
    )


class OutboxEvent(Base):
    __tablename__ = "outbox_events"
    __table_args__ = (
        UniqueConstraint(
            "aggregate_id",
            "event_type",
            name="uq_outbox_aggregate_event",
        ),
        Index("ix_outbox_due", "status", "next_attempt_at"),
    )

    event_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    aggregate_type: Mapped[str] = mapped_column(String(32), nullable=False, default="processing_job")
    aggregate_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("processing_jobs.id"),
        nullable=False,
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, default="job.dispatch")
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    lease_owner: Mapped[str | None] = mapped_column(String(128), nullable=True)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    job: Mapped["ProcessingJob"] = relationship(back_populates="outbox_events")


class KeyframeCleanup(Base):
    __tablename__ = "keyframe_cleanup"

    storage_key: Mapped[str] = mapped_column(Text, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )


class ClipCandidate(Base):
    __tablename__ = "clip_candidates"
    __table_args__ = (
        Index("ix_clip_candidates_source_video", "source_video_id"),
        Index("ix_clip_candidates_status", "status"),
        Index("ix_clip_candidates_analysis_job", "analysis_job_id"),
        Index("ix_clip_candidates_time_range", "source_video_id", "start_source_ms", "end_source_ms"),
    )

    candidate_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    source_video_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("source_videos.id", ondelete="CASCADE"),
        nullable=False,
    )
    start_source_ms: Mapped[int] = mapped_column(BigInteger, nullable=False)
    end_source_ms: Mapped[int] = mapped_column(BigInteger, nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="discovered")
    score_breakdown: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")
    transcript_excerpt: Mapped[str] = mapped_column(Text, nullable=False, default="")
    provider_evaluations: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    analysis_job_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("processing_jobs.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )
    drafts: Mapped[list["Draft"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )


class ModelEvaluation(Base):
    __tablename__ = "model_evaluations"
    __table_args__ = (
        Index("ix_model_evaluations_candidate", "candidate_id"),
        Index("ix_model_evaluations_provider_model", "provider", "model"),
    )

    evaluation_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    candidate_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("clip_candidates.candidate_id", ondelete="CASCADE"),
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    model: Mapped[str] = mapped_column(String(128), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(64), nullable=False)
    rubric_scores: Mapped[dict] = mapped_column(JSON, nullable=False)
    raw_output_ref: Mapped[str | None] = mapped_column(String(512), nullable=True)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    cost_estimate_usd: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    tokens_input: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_output: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )


class RoutingResolution(Base):
    __tablename__ = "routing_resolutions"
    __table_args__ = (
        Index("ix_routing_resolutions_workspace_profile_job", "workspace_id", "content_profile", "job_kind"),
        Index("ix_routing_resolutions_provider_model", "selected_provider", "selected_model"),
    )

    resolution_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
    )
    content_profile: Mapped[str] = mapped_column(String(32), nullable=False)
    job_kind: Mapped[str] = mapped_column(String(64), nullable=False)
    selected_provider: Mapped[str] = mapped_column(String(64), nullable=False)
    selected_model: Mapped[str] = mapped_column(String(128), nullable=False)
    routing_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    policy_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )


class JobCheckpoint(Base):
    __tablename__ = "job_checkpoints"
    __table_args__ = (
        Index("ix_job_checkpoints_job", "job_id"),
        Index("ix_job_checkpoints_status", "status"),
        UniqueConstraint("job_id", "stage_name", name="uq_job_checkpoint_stage"),
    )

    checkpoint_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    job_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("processing_jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    stage_name: Mapped[str] = mapped_column(String(64), nullable=False)
    stage_index: Mapped[int] = mapped_column(Integer, nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    error: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# =========================================================================
# AI-STORY-STUDIO-FOUNDATION-v1: Story Studio Models
# =========================================================================


class Story(Base):
    __tablename__ = "stories"
    __table_args__ = (
        Index("ix_stories_workspace", "workspace_id"),
        Index("ix_stories_owner", "owner_user_id"),
        Index("ix_stories_status", "status"),
        Index("ix_stories_template", "template_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
    )
    owner_user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    template_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("story_templates.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    logline: Mapped[str | None] = mapped_column(Text, nullable=True)
    synopsis: Mapped[str | None] = mapped_column(Text, nullable=True)
    genre: Mapped[str | None] = mapped_column(String(100), nullable=True)
    target_audience: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_length_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    story_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    exported_spec: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    exported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    template: Mapped["StoryTemplate | None"] = relationship(
        foreign_keys=[template_id],
    )
    beats: Mapped[list["StoryBeat"]] = relationship(
        back_populates="story",
        cascade="all, delete-orphan",
        order_by="StoryBeat.position",
    )
    characters: Mapped[list["StoryCharacter"]] = relationship(
        back_populates="story",
        cascade="all, delete-orphan",
    )
    generations: Mapped[list["StoryGeneration"]] = relationship(
        back_populates="story",
        cascade="all, delete-orphan",
    )
    drafts: Mapped[list["Draft"]] = relationship(
        back_populates="story",
        cascade="all, delete-orphan",
    )


class StoryTemplate(Base):
    __tablename__ = "story_templates"
    __table_args__ = (
        Index("ix_story_templates_workspace", "workspace_id"),
        Index("ix_story_templates_category", "category"),
        Index("ix_story_templates_public", "is_public"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    structure: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    default_characters: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    default_beats: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    is_public: Mapped[bool] = mapped_column(default=False, nullable=False)
    is_system: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    stories: Mapped[list["Story"]] = relationship(back_populates="template")


class StoryCharacter(Base):
    __tablename__ = "story_characters"
    __table_args__ = (
        Index("ix_story_characters_story", "story_id"),
        Index("ix_story_characters_workspace", "workspace_id"),
        Index("ix_story_characters_role", "role"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
    )
    story_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("stories.id", ondelete="CASCADE"),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[str] = mapped_column(String(100), nullable=False, default="supporting")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    traits: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    voice_reference_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    visual_reference_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    workspace: Mapped["Workspace"] = relationship()
    story: Mapped["Story | None"] = relationship(back_populates="characters")


class StoryBeat(Base):
    __tablename__ = "story_beats"
    __table_args__ = (
        Index("ix_story_beats_story", "story_id"),
        Index("ix_story_beats_position", "story_id", "position"),
        Index("ix_story_beats_type", "beat_type"),
        Index("ix_story_beats_candidate", "candidate_id"),
        UniqueConstraint("story_id", "position", name="uq_story_beats_story_position"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    story_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("stories.id", ondelete="CASCADE"),
        nullable=False,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    beat_type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    characters: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    time_of_day: Mapped[str | None] = mapped_column(String(50), nullable=True)
    duration_estimate_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    candidate_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("media_assets.id", ondelete="SET NULL"),
        nullable=True,
    )
    metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    story: Mapped["Story"] = relationship(back_populates="beats")
    candidate: Mapped["MediaAsset | None"] = relationship()


class StoryGeneration(Base):
    __tablename__ = "story_generations"
    __table_args__ = (
        Index("ix_story_generations_story", "story_id"),
        Index("ix_story_generations_status", "status"),
        Index("ix_story_generations_job", "job_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    story_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("stories.id", ondelete="CASCADE"),
        nullable=False,
    )
    job_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("processing_jobs.id", ondelete="SET NULL"),
        nullable=True,
    )
    generation_type: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    output: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsed_output: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    tokens_input: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_output: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_estimate_usd: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    story: Mapped["Story"] = relationship(back_populates="generations")


class Draft(Base):
    __tablename__ = "drafts"
    __table_args__ = (
        Index("ix_drafts_workspace", "workspace_id"),
        Index("ix_drafts_story", "story_id"),
        Index("ix_drafts_status", "status"),
        Index("ix_drafts_version", "version"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
    )
    story_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("stories.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_video_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("source_videos.id", ondelete="CASCADE"),
        nullable=False,
    )
    candidate_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("clip_candidates.candidate_id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="editing")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    timeline: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    source_map: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    workspace: Mapped["Workspace"] = relationship()
    story: Mapped["Story | None"] = relationship()
    source_video: Mapped["SourceRecord"] = relationship()
    candidate: Mapped["ClipCandidate | None"] = relationship()
    versions: Mapped[list["DraftVersion"]] = relationship(
        back_populates="draft",
        cascade="all, delete-orphan",
        order_by="DraftVersion.version",
    )
    tracks: Mapped[list["TimelineTrack"]] = relationship(
        back_populates="draft",
        cascade="all, delete-orphan",
        order_by="TimelineTrack.track_index",
    )


class DraftVersion(Base):
    __tablename__ = "draft_versions"
    __table_args__ = (
        Index("ix_draft_versions_draft", "draft_id"),
        Index("ix_draft_versions_version", "draft_id", "version"),
        UniqueConstraint("draft_id", "version", name="uq_draft_version"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    draft_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("drafts.id", ondelete="CASCADE"),
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    timeline: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    source_map: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    draft: Mapped["Draft"] = relationship(back_populates="versions")
    creator: Mapped["User"] = relationship()


class TimelineTrack(Base):
    __tablename__ = "timeline_tracks"
    __table_args__ = (
        Index("ix_timeline_tracks_draft", "draft_id"),
        UniqueConstraint("draft_id", "track_index", name="uq_timeline_track_index"),
        sa.CheckConstraint(
            "track_type IN ('video', 'audio', 'captions', 'broll', 'effects')",
            name="ck_timeline_track_type",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    draft_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("drafts.id", ondelete="CASCADE"),
        nullable=False,
    )
    track_index: Mapped[int] = mapped_column(Integer, nullable=False)
    track_type: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    is_locked: Mapped[bool] = mapped_column(default=False, nullable=False)
    is_muted: Mapped[bool] = mapped_column(default=False, nullable=False)
    is_solo: Mapped[bool] = mapped_column(default=False, nullable=False)
    volume: Mapped[float] = mapped_column(default=1.0, nullable=False)
    metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    draft: Mapped["Draft"] = relationship(back_populates="tracks")
    clips: Mapped[list["TimelineClip"]] = relationship(
        back_populates="track",
        cascade="all, delete-orphan",
        order_by="TimelineClip.start_time",
    )


class TimelineClip(Base):
    __tablename__ = "timeline_clips"
    __table_args__ = (
        Index("ix_timeline_clips_track", "track_id"),
        Index("ix_timeline_clips_source", "source_ref_id"),
        sa.CheckConstraint(
            "clip_type IN ('video', 'audio', 'caption', 'broll', 'effect')",
            name="ck_timeline_clip_type",
        ),
        sa.CheckConstraint("end_time > start_time", name="ck_timeline_clip_duration"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    track_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("timeline_tracks.id", ondelete="CASCADE"),
        nullable=False,
    )
    clip_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_ref_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source_ref_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    start_time: Mapped[int] = mapped_column(Integer, nullable=False)
    end_time: Mapped[int] = mapped_column(Integer, nullable=False)
    source_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    properties: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    track: Mapped["TimelineTrack"] = relationship(back_populates="clips")


class Render(Base):
    __tablename__ = "renders"
    __table_args__ = (
        Index("ix_renders_draft", "draft_id"),
        Index("ix_renders_status", "status"),
        Index("ix_renders_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    draft_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("drafts.id", ondelete="CASCADE"),
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued")
    variant: Mapped[str] = mapped_column(String(32), nullable=False)
    file_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    storage_key: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    validation_passed: Mapped[bool] = mapped_column(default=False, nullable=False)
    qa_details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    ffmpeg_command: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    draft: Mapped["Draft"] = relationship()
    variants: Mapped[list["RenderVariant"]] = relationship(
        back_populates="render",
        cascade="all, delete-orphan",
        order_by="RenderVariant.variant",
    )


class RenderVariant(Base):
    __tablename__ = "render_variants"
    __table_args__ = (
        Index("ix_render_variants_render", "render_id"),
        UniqueConstraint("render_id", "variant", name="uq_render_variant"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    render_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("renders.id", ondelete="CASCADE"),
        nullable=False,
    )
    variant: Mapped[str] = mapped_column(String(32), nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    aspect_ratio: Mapped[str] = mapped_column(String(16), nullable=False)
    file_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    storage_key: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    validation_passed: Mapped[bool] = mapped_column(default=False, nullable=False)
    qa_details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    ffmpeg_command: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    render: Mapped["Render"] = relationship(back_populates="variants")


class SocialAccount(Base):
    __tablename__ = "social_accounts"
    __table_args__ = (
        sa.Index("ix_social_accounts_workspace", "workspace_id"),
        sa.Index("ix_social_accounts_platform", "platform"),
        sa.Index("ix_social_accounts_status", "status"),
        sa.UniqueConstraint(
            "workspace_id",
            "platform",
            "platform_account_id",
            name="uq_social_accounts_workspace_platform_account",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    platform_account_id: Mapped[str] = mapped_column(String(128), nullable=False)
    username: Mapped[str] = mapped_column(String(255), nullable=False)
    scopes: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="connected"
    )
    connected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    credentials: Mapped["OAuthCredential"] = relationship(
        back_populates="social_account",
        cascade="all, delete-orphan",
        uselist=False,
    )
    policies: Mapped[list["PublishingPolicy"]] = relationship(
        back_populates="account",
        cascade="all, delete-orphan",
    )


class OAuthCredential(Base):
    __tablename__ = "oauth_credentials"
    __table_args__ = (
        sa.Index("ix_oauth_credentials_social_account", "social_account_id"),
        sa.Index("ix_oauth_credentials_expires_at", "expires_at"),
        sa.UniqueConstraint(
            "social_account_id",
            name="uq_oauth_credentials_social_account",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    social_account_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("social_accounts.id", ondelete="CASCADE"),
        nullable=False,
    )
    encrypted_token_ref: Mapped[str] = mapped_column(Text, nullable=False)
    token_type: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    scopes: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    social_account: Mapped["SocialAccount"] = relationship(
        back_populates="credentials"
    )


class PublishingPolicy(Base):
    __tablename__ = "publishing_policies"
    __table_args__ = (
        sa.Index("ix_publishing_policies_workspace", "workspace_id"),
        sa.Index("ix_publishing_policies_account", "account_id"),
        sa.Index("ix_publishing_policies_category", "category"),
        sa.UniqueConstraint(
            "account_id",
            "category",
            name="uq_publishing_policies_account_category",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    account_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("social_accounts.id", ondelete="CASCADE"),
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False)
    auto_publish_enabled: Mapped[bool] = mapped_column(default=False, nullable=False)
    auto_publish_rules: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    limits: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    thresholds: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    account: Mapped["SocialAccount"] = relationship(back_populates="policies")


class ScheduledPost(Base):
    """Scheduled publish job per workspace (PUB-002).

    State machine:
      draft -> awaiting_approval -> scheduled -> claimed -> uploading ->
      processing_on_platform -> published
      Any state -> failed / cancelled / needs_reconnect / rejected
      published/failed -> retry_wait -> unknown_outcome -> (reconcile) -> scheduled/failed
    """

    __tablename__ = "scheduled_posts"
    __table_args__ = (
        sa.Index("ix_scheduled_posts_workspace", "workspace_id"),
        sa.Index("ix_scheduled_posts_state", "state"),
        sa.Index("ix_scheduled_posts_due_at", "due_at"),
        sa.Index("ix_scheduled_posts_social_account", "social_account_id"),
        sa.Index("ix_scheduled_posts_recurrence", "recurrence_id"),
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["social_account_id"],
            ["social_accounts.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["recurrence_id"],
            ["publishing_schedules.id"],
            ondelete="SET NULL",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36), nullable=False
    )
    clip_version_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    social_account_id: Mapped[str] = mapped_column(
        String(36), nullable=False
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    due_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    state: Mapped[str] = mapped_column(
        String(32), nullable=False, default="draft"
    )
    recurrence_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    attempts: Mapped[list["PublishingAttempt"]] = relationship(
        back_populates="scheduled_post",
        cascade="all, delete-orphan",
    )
    platform_post: Mapped["PlatformPost | None"] = relationship(
        back_populates="scheduled_post",
        cascade="all, delete-orphan",
        uselist=False,
    )


class PublishingAttempt(Base):
    """Idempotent publish attempt tracking (PUB-002)."""

    __tablename__ = "publishing_attempts"
    __table_args__ = (
        sa.Index("ix_publishing_attempts_scheduled_post", "scheduled_post_id"),
        sa.Index("ix_publishing_attempts_idempotency_key", "idempotency_key", unique=True),
        ForeignKeyConstraint(
            ["scheduled_post_id"],
            ["scheduled_posts.id"],
            ondelete="CASCADE",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scheduled_post_id: Mapped[str] = mapped_column(
        String(36), nullable=False
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(128), nullable=False
    )
    request_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    response_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    retries: Mapped[int] = mapped_column(default=0, nullable=False)
    error: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    scheduled_post: Mapped["ScheduledPost"] = relationship(back_populates="attempts")


class PlatformPost(Base):
    """Confirmed platform post record (PUB-002)."""

    __tablename__ = "platform_posts"
    __table_args__ = (
        sa.Index("ix_platform_posts_scheduled_post", "scheduled_post_id"),
        sa.Index("ix_platform_posts_external_id", "external_post_id"),
        ForeignKeyConstraint(
            ["scheduled_post_id"],
            ["scheduled_posts.id"],
            ondelete="CASCADE",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scheduled_post_id: Mapped[str] = mapped_column(
        String(36), nullable=False
    )
    external_post_id: Mapped[str] = mapped_column(String(255), nullable=False)
    permalink: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    scheduled_post: Mapped["ScheduledPost"] = relationship(back_populates="platform_post")


# =========================================================================
# PUB-003: Automatic & Hybrid Publishing, Cron Scheduler
# =========================================================================


class PublishingSchedule(Base):
    """Recurring/cron-based publishing schedule (PUB-003).

    Defines a recurring publish job that fires according to a cron expression.
    Each run generates a scheduled_post linked via recurrence_id.
    """

    __tablename__ = "publishing_schedules"
    __table_args__ = (
        sa.Index("ix_publishing_schedules_workspace", "workspace_id"),
        sa.Index("ix_publishing_schedules_state", "state"),
        sa.Index("ix_publishing_schedules_next_run", "next_run_at"),
        sa.Index("ix_publishing_schedules_social_account", "social_account_id"),
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["clip_version_id"],
            ["renders.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["social_account_id"],
            ["social_accounts.id"],
            ondelete="CASCADE",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36), nullable=False
    )
    clip_version_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True
    )
    social_account_id: Mapped[str] = mapped_column(
        String(36), nullable=False
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    cron_expression: Mapped[str] = mapped_column(String(64), nullable=False)
    recurrence_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    next_run_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    state: Mapped[str] = mapped_column(
        String(16), nullable=False, default="active"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )


class FallbackPolicy(Base):
    """Workspace-scoped transcription fallback policy (TRN-002).

    Defines the ordered provider chain, max attempts, and retry delay
    used when the primary transcription provider fails.
    """

    __tablename__ = "fallback_policies"
    __table_args__ = (
        sa.Index("ix_fallback_policies_workspace", "workspace_id"),
        sa.UniqueConstraint("workspace_id", name="uq_fallback_policies_workspace"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    provider_chain: Mapped[list[str]] = mapped_column(
        JSON, nullable=False, default=list
    )
    max_attempts: Mapped[int] = mapped_column(default=3, nullable=False)
    retry_delay_ms: Mapped[int] = mapped_column(default=1000, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )


class FallbackHistory(Base):
    """Per-attempt fallback history for a transcript (TRN-002).

    Records each provider attempt in a fallback chain: provider name,
    error code, timestamp, and outcome.
    """

    __tablename__ = "fallback_history"
    __table_args__ = (
        sa.Index("ix_fallback_history_transcript", "transcript_id"),
        sa.Index("ix_fallback_history_transcript_attempt", "transcript_id", "attempt_index"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    transcript_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transcripts.id", ondelete="CASCADE"),
        nullable=False,
    )
    attempt_index: Mapped[int] = mapped_column(Integer, nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)  # succeeded | failed | skipped
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class PublishingPolicyRule(Base):
    """Automatic publishing policy rule (PUB-003).

    Condition → action rules evaluated by the policy evaluator to decide
    whether a clip should be auto-published or requires manual approval.
    """

    __tablename__ = "publishing_policy_rules"
    __table_args__ = (
        sa.Index("ix_publishing_policy_rules_policy", "policy_id"),
        sa.Index("ix_publishing_policy_rules_condition", "condition_type"),
        ForeignKeyConstraint(
            ["policy_id"],
            ["publishing_policies.id"],
            ondelete="CASCADE",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    policy_id: Mapped[str] = mapped_column(
        String(36), nullable=False
    )
    condition_type: Mapped[str] = mapped_column(String(64), nullable=False)
    condition_value: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    priority: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


# =========================================================================
# AN-001: Analytics snapshots, performance comparison, historical recommendations
# =========================================================================


class AnalyticsSnapshot(Base):
    """Timestamped platform metric snapshot per post/source/candidate (AN-001, FR-040/FR-041).

    Workspace-isolated via workspace_id. Linked to publishing posts, candidates and sources
    so metrics can be aggregated and compared across creative dimensions.
    """

    __tablename__ = "analytics_snapshots"
    __table_args__ = (
        sa.Index("ix_analytics_snapshots_workspace", "workspace_id"),
        sa.Index("ix_analytics_snapshots_post", "post_id"),
        sa.Index("ix_analytics_snapshots_candidate", "candidate_id"),
        sa.Index("ix_analytics_snapshots_source", "source_id"),
        sa.Index("ix_analytics_snapshots_platform_metric", "platform", "metric_type"),
        sa.Index("ix_analytics_snapshots_recorded_at", "recorded_at"),
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["post_id"],
            ["platform_posts.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["candidate_id"],
            ["clip_candidates.candidate_id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["source_id"],
            ["source_videos.id"],
            ondelete="SET NULL",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    post_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    candidate_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    platform: Mapped[str] = mapped_column(String(64), nullable=False)
    metric_type: Mapped[str] = mapped_column(String(64), nullable=False)
    metric_value: Mapped[float] = mapped_column(Numeric(14, 6), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    snapshot_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class SecurityAuditLog(Base):
    """Security audit log entry for security events (SEC-001).

    Records authentication failures, rate limit hits, suspicious activity,
    and other security-relevant events with workspace isolation.
    """

    __tablename__ = "security_audit_log"
    __table_args__ = (
        sa.Index("ix_security_audit_log_workspace", "workspace_id"),
        sa.Index("ix_security_audit_log_event_type", "event_type"),
        sa.Index("ix_security_audit_log_created_at", "created_at"),
        sa.Index("ix_security_audit_log_actor_user", "actor_user_id"),
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    actor_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="info")
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)
    endpoint: Mapped[str | None] = mapped_column(String(512), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class AnalyticsRecommendation(Base):
    """Historical performance-based recommendation with confidence framing (AN-001, FR-043).

    Recommendations are explicitly framed as probabilistic signals, not guaranteed predictions.
    """

    __tablename__ = "analytics_recommendations"
    __table_args__ = (
        sa.Index("ix_analytics_recommendations_workspace", "workspace_id"),
        sa.Index("ix_analytics_recommendations_category", "category"),
        sa.Index("ix_analytics_recommendations_generated_at", "generated_at"),
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    hook_style: Mapped[str | None] = mapped_column(String(64), nullable=True)
    duration_bucket: Mapped[str | None] = mapped_column(String(32), nullable=True)
    format: Mapped[str | None] = mapped_column(String(64), nullable=True)
    provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    schedule_slot: Mapped[str | None] = mapped_column(String(64), nullable=True)
    avg_views: Mapped[float | None] = mapped_column(Numeric(14, 6), nullable=True)
    avg_engagement: Mapped[float | None] = mapped_column(Numeric(14, 6), nullable=True)
    confidence_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ---------------------------------------------------------------------------
# BKP-001: Backups — Media/DB Retention and Restore
# ---------------------------------------------------------------------------


class Backup(Base):
    """Central backup job record for all backup types (db|media|config|full).

    Workspace-scoped via workspace_id. Stores metadata about each backup job
    including the object storage path, checksum, size and verification state.
    """

    __tablename__ = "backups"
    __table_args__ = (
        sa.Index("ix_backups_workspace", "workspace_id"),
        sa.Index("ix_backups_workspace_status", "workspace_id", "status"),
        sa.Index("ix_backups_workspace_type", "workspace_id", "backup_type"),
        sa.Index("ix_backups_created_at", "created_at"),
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["retention_policy_id"],
            ["backup_retention_policies.id"],
            ondelete="SET NULL",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    backup_type: Mapped[str] = mapped_column(String(16), nullable=False)  # db|media|config|full
    status: Mapped[str] = mapped_column(String(16), nullable=False)  # pending|running|success|failed|verified
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    file_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)  # object storage path
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)  # sha256
    retention_policy_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_result: Mapped[str | None] = mapped_column(String(32), nullable=True)  # success|failed|null
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class BackupRetentionPolicy(Base):
    """User-configurable retention policy (daily/weekly/monthly) for a workspace."""

    __tablename__ = "backup_retention_policies"
    __table_args__ = (
        sa.Index("ix_backup_retention_policies_workspace", "workspace_id"),
        sa.Index("ix_backup_retention_policies_active", "workspace_id", "is_active"),
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    schedule_cron: Mapped[str] = mapped_column(String(64), nullable=False)  # cron expression
    retention_daily_count: Mapped[int] = mapped_column(Integer, nullable=False, default=7)
    retention_weekly_count: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    retention_monthly_count: Mapped[int] = mapped_column(Integer, nullable=False, default=6)
    retention_max_age_days: Mapped[int] = mapped_column(Integer, nullable=False, default=90)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class BackupRestoreVerification(Base):
    """Restore verification run results per backup."""

    __tablename__ = "backup_restore_verifications"
    __table_args__ = (
        sa.Index("ix_backup_restore_verifications_backup", "backup_id"),
        sa.Index("ix_backup_restore_verifications_workspace", "workspace_id"),
        sa.Index("ix_backup_restore_verifications_status", "workspace_id", "status"),
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["backup_id"],
            ["backups.id"],
            ondelete="CASCADE",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    backup_id: Mapped[str] = mapped_column(String(36), nullable=False)
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)  # pending|running|success|failed
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class AlertRule(Base):
    """Alert rule definition for workspace-scoped alerting (MON-001).

    Defines a metric, condition, and threshold that, when exceeded, triggers
    an alert for the owning workspace.
    """

    __tablename__ = "alert_rule"
    __table_args__ = (
        sa.Index("ix_alert_rule_workspace", "workspace_id"),
        sa.Index("ix_alert_rule_metric", "metric"),
        sa.Index("ix_alert_rule_enabled", "enabled"),
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    metric: Mapped[str] = mapped_column(String(128), nullable=False)
    condition: Mapped[str] = mapped_column(String(32), nullable=False)
    threshold: Mapped[float] = mapped_column(sa.Float(), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="warning")
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    notification_channels: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )


class AlertTrigger(Base):
    """Alert firing history for workspace-scoped alerting (MON-001).

    Records each time an alert rule condition is met, including the metric
    value observed and resolution status.
    """

    __tablename__ = "alert_trigger"
    __table_args__ = (
        sa.Index("ix_alert_trigger_rule", "rule_id"),
        sa.Index("ix_alert_trigger_workspace", "workspace_id"),
        sa.Index("ix_alert_trigger_fired_at", "fired_at"),
        ForeignKeyConstraint(
            ["rule_id"],
            ["alert_rule.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        PrimaryKeyConstraint("id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    rule_id: Mapped[str] = mapped_column(String(36), nullable=False)
    workspace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    metric_value: Mapped[float] = mapped_column(sa.Float(), nullable=False)
    fired_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    notification_sent: Mapped[bool] = mapped_column(default=False, nullable=False)
