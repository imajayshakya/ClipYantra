"""TRN-002: Transcription fallback columns.

Revision ID: 20261224_005
Revises: 20261224_004
Create Date: 2026-12-24

"""
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "20261224_005"
down_revision: str | Sequence[str] | None = "20261224_004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


def upgrade() -> None:
    with op.batch_alter_table("transcripts") as batch_op:
        batch_op.add_column(
            sa.Column("primary_provider", sa.String(length=32), nullable=True)
        )
        batch_op.add_column(
            sa.Column("fallback_used", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch_op.add_column(
            sa.Column("fallback_provider", sa.String(length=32), nullable=True)
        )
        batch_op.add_column(
            sa.Column("fallback_chain", sa.JSON(), nullable=True)
        )


def downgrade() -> None:
    with op.batch_alter_table("transcripts") as batch_op:
        batch_op.drop_column("fallback_chain")
        batch_op.drop_column("fallback_provider")
        batch_op.drop_column("fallback_used")
        batch_op.drop_column("primary_provider")
