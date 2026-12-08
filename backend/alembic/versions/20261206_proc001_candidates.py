"""PROC-001: Candidate processing tables.

Revision ID: 20261206_proc001
Revises: 20261204_003
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy import (
    JSON,
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)

from alembic import op

revision: str = "20261206_proc001"
down_revision: str | Sequence[str] | None = "d067c10eb81c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # clip_candidates - append-only candidates produced by analysis jobs
    op.create_table(
        "clip_candidates",
        sa.Column("candidate_id", sa.String(length=36), nullable=False),
        sa.Column(
            "source_video_id",
            sa.String(length=36),
            ForeignKey("source_videos.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("start_source_ms", BigInteger, nullable=False),
        sa.Column("end_source_ms", BigInteger, nullable=False),
        sa.Column("category", String(length=32), nullable=False),
        sa.Column(
            "status", String(length=32), nullable=False, server_default="discovered"
        ),
        sa.Column(
            "score_breakdown", JSON, nullable=False, server_default=sa.text("'{}'")
        ),
        sa.Column("rationale", Text, nullable=False, server_default=""),
        sa.Column("transcript_excerpt", Text, nullable=False, server_default=""),
        sa.Column(
            "provider_evaluations", JSON, nullable=False, server_default=sa.text("'[]'")
        ),
        sa.Column(
            "analysis_job_id",
            sa.String(length=36),
            ForeignKey("processing_jobs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("candidate_id"),
        sa.CheckConstraint(
            "end_source_ms > start_source_ms", name="ck_candidate_time_range"
        ),
    )
    op.create_index(
        "ix_clip_candidates_source_video", "clip_candidates", ["source_video_id"]
    )
    op.create_index("ix_clip_candidates_status", "clip_candidates", ["status"])
    op.create_index(
        "ix_clip_candidates_analysis_job", "clip_candidates", ["analysis_job_id"]
    )
    op.create_index(
        "ix_clip_candidates_time_range",
        "clip_candidates",
        ["source_video_id", "start_source_ms", "end_source_ms"],
    )

    # model_evaluations - per-candidate model evaluation records
    op.create_table(
        "model_evaluations",
        sa.Column("evaluation_id", sa.String(length=36), nullable=False),
        sa.Column(
            "candidate_id",
            sa.String(length=36),
            ForeignKey("clip_candidates.candidate_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", String(length=64), nullable=False),
        sa.Column("model", String(length=128), nullable=False),
        sa.Column("prompt_version", String(length=64), nullable=False),
        sa.Column("rubric_scores", JSON, nullable=False),
        sa.Column("raw_output_ref", String(length=512), nullable=True),
        sa.Column("latency_ms", Integer, nullable=False),
        sa.Column("cost_estimate_usd", Numeric(10, 6), nullable=True),
        sa.Column("tokens_input", Integer, nullable=True),
        sa.Column("tokens_output", Integer, nullable=True),
        sa.Column(
            "created_at",
            DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("evaluation_id"),
    )
    op.create_index(
        "ix_model_evaluations_candidate", "model_evaluations", ["candidate_id"]
    )
    op.create_index(
        "ix_model_evaluations_provider_model", "model_evaluations", ["provider", "model"]
    )

    # routing_resolutions - records provider routing decisions per workspace/profile/job
    op.create_table(
        "routing_resolutions",
        sa.Column("resolution_id", sa.String(length=36), nullable=False),
        sa.Column(
            "workspace_id",
            sa.String(length=36),
            ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("content_profile", String(length=32), nullable=False),
        sa.Column("job_kind", String(length=64), nullable=False),
        sa.Column("selected_provider", String(length=64), nullable=False),
        sa.Column("selected_model", String(length=128), nullable=False),
        sa.Column("routing_mode", String(length=32), nullable=False),
        sa.Column("policy_version", String(length=64), nullable=True),
        sa.Column(
            "created_at",
            DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("resolution_id"),
    )
    op.create_index(
        "ix_routing_resolutions_workspace_profile_job",
        "routing_resolutions",
        ["workspace_id", "content_profile", "job_kind"],
    )
    op.create_index(
        "ix_routing_resolutions_provider_model",
        "routing_resolutions",
        ["selected_provider", "selected_model"],
    )

    # job_checkpoints - stage checkpoints for durable job execution
    op.create_table(
        "job_checkpoints",
        sa.Column("checkpoint_id", sa.String(length=36), nullable=False),
        sa.Column(
            "job_id",
            sa.String(length=36),
            ForeignKey("processing_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("stage_name", String(length=64), nullable=False),
        sa.Column("stage_index", Integer, nullable=False),
        sa.Column("payload", JSON, nullable=False),
        sa.Column("status", String(length=32), nullable=False, server_default="pending"),
        sa.Column("error", JSON, nullable=True),
        sa.Column(
            "created_at",
            DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("completed_at", DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("checkpoint_id"),
        sa.UniqueConstraint("job_id", "stage_name", name="uq_job_checkpoint_stage"),
    )
    op.create_index("ix_job_checkpoints_job", "job_checkpoints", ["job_id"])
    op.create_index("ix_job_checkpoints_status", "job_checkpoints", ["status"])


def downgrade() -> None:
    op.drop_table("job_checkpoints")
    op.drop_table("routing_resolutions")
    op.drop_table("model_evaluations")
    op.drop_table("clip_candidates")
