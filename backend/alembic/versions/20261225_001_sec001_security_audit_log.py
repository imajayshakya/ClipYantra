"""SEC-001: Security audit log table.

Revision ID: 20261225_001
Revises: 20261224_006
Create Date: 2026-12-25

"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "20261225_001"
down_revision: str | Sequence[str] | None = "20261224_006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


def upgrade() -> None:
    op.create_table(
        "security_audit_log",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("actor_user_id", sa.String(length=36), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False, server_default="info"),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column("endpoint", sa.String(length=512), nullable=True),
        sa.Column("details", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_security_audit_log_workspace",
        "security_audit_log",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_security_audit_log_event_type",
        "security_audit_log",
        ["event_type"],
        unique=False,
    )
    op.create_index(
        "ix_security_audit_log_created_at",
        "security_audit_log",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "ix_security_audit_log_actor_user",
        "security_audit_log",
        ["actor_user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_security_audit_log_actor_user", table_name="security_audit_log"
    )
    op.drop_index(
        "ix_security_audit_log_created_at", table_name="security_audit_log"
    )
    op.drop_index(
        "ix_security_audit_log_event_type", table_name="security_audit_log"
    )
    op.drop_index(
        "ix_security_audit_log_workspace", table_name="security_audit_log"
    )
    op.drop_table("security_audit_log")
