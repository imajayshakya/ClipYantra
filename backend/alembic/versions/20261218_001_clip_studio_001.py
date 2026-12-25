"""CLIP-STUDIO-001: Clip Studio Editor Foundation tables.

Revision ID: 20261218_001
Revises: 20261212_001
Create Date: 2026-12-18

"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "20261218_001"
down_revision: str = "20261212_001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


def upgrade() -> None:
    # Drafts table
    op.create_table(
        "drafts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("story_id", sa.String(length=36), nullable=True),
        sa.Column("source_video_id", sa.String(length=36), nullable=False),
        sa.Column("candidate_id", sa.String(length=36), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, default="editing"),
        sa.Column("version", sa.Integer(), nullable=False, default=1),
        sa.Column("timeline", sa.JSON(), nullable=False),
        sa.Column("source_map", sa.JSON(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["clip_candidates.candidate_id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_video_id"],
            ["source_videos.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["story_id"],
            ["stories.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_drafts_workspace",
        "drafts",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_drafts_story",
        "drafts",
        ["story_id"],
        unique=False,
    )
    op.create_index(
        "ix_drafts_status",
        "drafts",
        ["status"],
        unique=False,
    )
    op.create_index(
        "ix_drafts_version",
        "drafts",
        ["version"],
        unique=False,
    )

    # Draft Versions table
    op.create_table(
        "draft_versions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("draft_id", sa.String(length=36), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("timeline", sa.JSON(), nullable=False),
        sa.Column("source_map", sa.JSON(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=False),
        sa.Column("change_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["draft_id"],
            ["drafts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("draft_id", "version", name="uq_draft_version"),
    )
    op.create_index(
        "ix_draft_versions_draft",
        "draft_versions",
        ["draft_id"],
        unique=False,
    )
    op.create_index(
        "ix_draft_versions_version",
        "draft_versions",
        ["draft_id", "version"],
        unique=False,
    )

    # Timeline Tracks table
    op.create_table(
        "timeline_tracks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("draft_id", sa.String(length=36), nullable=False),
        sa.Column("track_index", sa.Integer(), nullable=False),
        sa.Column("track_type", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=True),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, default=True),
        sa.Column("is_locked", sa.Boolean(), nullable=False, default=False),
        sa.Column("volume", sa.Float(), nullable=False, default=1.0),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["draft_id"],
            ["drafts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("draft_id", "track_index", name="uq_timeline_track_index"),
        sa.CheckConstraint(
            "track_type IN ('video', 'audio', 'captions', 'broll', 'effects')",
            name="ck_timeline_track_type",
        ),
    )
    op.create_index(
        "ix_timeline_tracks_draft",
        "timeline_tracks",
        ["draft_id"],
        unique=False,
    )

    # Timeline Clips table
    op.create_table(
        "timeline_clips",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("track_id", sa.String(length=36), nullable=False),
        sa.Column("clip_type", sa.String(length=32), nullable=False),
        sa.Column("source_ref_id", sa.String(length=36), nullable=True),
        sa.Column("source_ref_type", sa.String(length=32), nullable=True),
        sa.Column("start_time", sa.Integer(), nullable=False),
        sa.Column("end_time", sa.Integer(), nullable=False),
        sa.Column("source_start", sa.Integer(), nullable=True),
        sa.Column("source_end", sa.Integer(), nullable=True),
        sa.Column("properties", sa.JSON(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["track_id"],
            ["timeline_tracks.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "clip_type IN ('video', 'audio', 'caption', 'broll', 'effect')",
            name="ck_timeline_clip_type",
        ),
        sa.CheckConstraint("end_time > start_time", name="ck_timeline_clip_duration"),
    )
    op.create_index(
        "ix_timeline_clips_track",
        "timeline_clips",
        ["track_id"],
        unique=False,
    )
    op.create_index(
        "ix_timeline_clips_source",
        "timeline_clips",
        ["source_ref_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_timeline_clips_source", table_name="timeline_clips")
    op.drop_index("ix_timeline_clips_track", table_name="timeline_clips")
    op.drop_table("timeline_clips")

    op.drop_index("ix_timeline_tracks_draft", table_name="timeline_tracks")
    op.drop_table("timeline_tracks")

    op.drop_index("ix_draft_versions_version", table_name="draft_versions")
    op.drop_index("ix_draft_versions_draft", table_name="draft_versions")
    op.drop_table("draft_versions")

    op.drop_index("ix_drafts_version", table_name="drafts")
    op.drop_index("ix_drafts_status", table_name="drafts")
    op.drop_index("ix_drafts_story", table_name="drafts")
    op.drop_index("ix_drafts_workspace", table_name="drafts")
    op.drop_table("drafts")