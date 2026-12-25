"""CLIP-STUDIO-002: Render and RenderVariant tables for Clip Studio export.

Revision ID: 20261218_002
Revises: 20261218_001
Create Date: 2026-12-18

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261218_002"
down_revision: str = "20261218_001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Renders table
    op.create_table(
        "renders",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("draft_id", sa.String(length=36), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, default="queued"),
        sa.Column("variant", sa.String(length=32), nullable=False),
        sa.Column("file_path", sa.String(length=1024), nullable=True),
        sa.Column("storage_key", sa.String(length=1024), nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("duration_ms", sa.BigInteger(), nullable=True),
        sa.Column("validation_passed", sa.Boolean(), nullable=False, default=False),
        sa.Column("qa_details", sa.JSON(), nullable=False),
        sa.Column("ffmpeg_command", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["draft_id"],
            ["drafts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_renders_draft", "renders", ["draft_id"], unique=False)
    op.create_index("ix_renders_status", "renders", ["status"], unique=False)
    op.create_index("ix_renders_created_at", "renders", ["created_at"], unique=False)

    # Render Variants table
    op.create_table(
        "render_variants",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("render_id", sa.String(length=36), nullable=False),
        sa.Column("variant", sa.String(length=32), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("aspect_ratio", sa.String(length=16), nullable=False),
        sa.Column("file_path", sa.String(length=1024), nullable=True),
        sa.Column("storage_key", sa.String(length=1024), nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("duration_ms", sa.BigInteger(), nullable=True),
        sa.Column("validation_passed", sa.Boolean(), nullable=False, default=False),
        sa.Column("qa_details", sa.JSON(), nullable=False),
        sa.Column("ffmpeg_command", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["render_id"],
            ["renders.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("render_id", "variant", name="uq_render_variant"),
    )
    op.create_index("ix_render_variants_render", "render_variants", ["render_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_render_variants_render", table_name="render_variants")
    op.drop_table("render_variants")

    op.drop_index("ix_renders_created_at", table_name="renders")
    op.drop_index("ix_renders_status", table_name="renders")
    op.drop_index("ix_renders_draft", table_name="renders")
    op.drop_table("renders")
