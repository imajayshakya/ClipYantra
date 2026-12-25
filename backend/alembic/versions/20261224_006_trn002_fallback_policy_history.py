"""TRN-002: Fallback policy and fallback history tables.

Revision ID: 20261224_006
Revises: 20261224_005
Create Date: 2026-12-24

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261224_006"
down_revision: str | Sequence[str] | None = "20261224_005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "fallback_policies",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column(
            "workspace_id", sa.String(length=36), nullable=False
        ),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("provider_chain", sa.JSON(), nullable=False),
        sa.Column(
            "max_attempts", sa.Integer(), nullable=False, server_default="3"
        ),
        sa.Column(
            "retry_delay_ms", sa.Integer(), nullable=False, server_default="1000"
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workspace_id", name="uq_fallback_policies_workspace"),
    )
    op.create_index(
        op.f("ix_fallback_policies_workspace"),
        "fallback_policies",
        ["workspace_id"],
        unique=False,
    )

    op.create_table(
        "fallback_history",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column(
            "transcript_id",
            sa.String(length=36),
            nullable=False,
        ),
        sa.Column("attempt_index", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("outcome", sa.String(length=16), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["transcript_id"],
            ["transcripts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_fallback_history_transcript"),
        "fallback_history",
        ["transcript_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_fallback_history_transcript_attempt"),
        "fallback_history",
        ["transcript_id", "attempt_index"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_fallback_history_transcript_attempt"),
        table_name="fallback_history",
    )
    op.drop_index(
        op.f("ix_fallback_history_transcript"),
        table_name="fallback_history",
    )
    op.drop_table("fallback_history")
    op.drop_index(
        op.f("ix_fallback_policies_workspace"),
        table_name="fallback_policies",
    )
    op.drop_table("fallback_policies")
