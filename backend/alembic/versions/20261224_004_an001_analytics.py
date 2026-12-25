"""AN-001: Analytics snapshots and recommendations tables.

Revision ID: 20261224_004
Revises: 20261223_003
Create Date: 2026-12-24

"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "20261224_004"
down_revision: str | Sequence[str] | None = "20261223_003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


def upgrade() -> None:
    # analytics_snapshots table
    op.create_table(
        "analytics_snapshots",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("post_id", sa.String(length=36), nullable=True),
        sa.Column("candidate_id", sa.String(length=36), nullable=True),
        sa.Column("source_id", sa.String(length=36), nullable=True),
        sa.Column("platform", sa.String(length=64), nullable=False),
        sa.Column("metric_type", sa.String(length=64), nullable=False),
        sa.Column("metric_value", sa.Numeric(precision=14, scale=6), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("snapshot_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["post_id"], ["platform_posts.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["candidate_id"], ["clip_candidates.candidate_id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["source_videos.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_analytics_snapshots_workspace",
        "analytics_snapshots",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_analytics_snapshots_post",
        "analytics_snapshots",
        ["post_id"],
        unique=False,
    )
    op.create_index(
        "ix_analytics_snapshots_candidate",
        "analytics_snapshots",
        ["candidate_id"],
        unique=False,
    )
    op.create_index(
        "ix_analytics_snapshots_source",
        "analytics_snapshots",
        ["source_id"],
        unique=False,
    )
    op.create_index(
        "ix_analytics_snapshots_platform_metric",
        "analytics_snapshots",
        ["platform", "metric_type"],
        unique=False,
    )
    op.create_index(
        "ix_analytics_snapshots_recorded_at",
        "analytics_snapshots",
        ["recorded_at"],
        unique=False,
    )

    # analytics_recommendations table
    op.create_table(
        "analytics_recommendations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("hook_style", sa.String(length=64), nullable=True),
        sa.Column("duration_bucket", sa.String(length=32), nullable=True),
        sa.Column("format", sa.String(length=64), nullable=True),
        sa.Column("provider", sa.String(length=64), nullable=True),
        sa.Column("schedule_slot", sa.String(length=64), nullable=True),
        sa.Column("avg_views", sa.Numeric(precision=14, scale=6), nullable=True),
        sa.Column("avg_engagement", sa.Numeric(precision=14, scale=6), nullable=True),
        sa.Column("confidence_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("sample_count", sa.Integer(), nullable=False, default=0),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_analytics_recommendations_workspace",
        "analytics_recommendations",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_analytics_recommendations_category",
        "analytics_recommendations",
        ["category"],
        unique=False,
    )
    op.create_index(
        "ix_analytics_recommendations_generated_at",
        "analytics_recommendations",
        ["generated_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("analytics_recommendations")
    op.drop_index(
        "ix_analytics_snapshots_recorded_at", table_name="analytics_snapshots"
    )
    op.drop_index(
        "ix_analytics_snapshots_platform_metric", table_name="analytics_snapshots"
    )
    op.drop_index("ix_analytics_snapshots_source", table_name="analytics_snapshots")
    op.drop_index(
        "ix_analytics_snapshots_candidate", table_name="analytics_snapshots"
    )
    op.drop_index("ix_analytics_snapshots_post", table_name="analytics_snapshots")
    op.drop_index(
        "ix_analytics_snapshots_workspace", table_name="analytics_snapshots"
    )
    op.drop_table("analytics_snapshots")
