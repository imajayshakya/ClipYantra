"""BKP-001: Backups — Media/DB Retention and Restore.

Revision ID: 20261225_002
Revises: 20261225_001
Create Date: 2026-12-25

"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "20261225_002"
down_revision: str | Sequence[str] | None = "20261225_001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


def upgrade() -> None:
    op.create_table(
        "backup_retention_policies",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("schedule_cron", sa.String(length=64), nullable=False),
        sa.Column("retention_daily_count", sa.Integer(), nullable=False, server_default="7"),
        sa.Column("retention_weekly_count", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("retention_monthly_count", sa.Integer(), nullable=False, server_default="6"),
        sa.Column("retention_max_age_days", sa.Integer(), nullable=False, server_default="90"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_backup_retention_policies_workspace",
        "backup_retention_policies",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_backup_retention_policies_active",
        "backup_retention_policies",
        ["workspace_id", "is_active"],
        unique=False,
    )

    op.create_table(
        "backups",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("backup_type", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("file_path", sa.String(length=1024), nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("checksum", sa.String(length=128), nullable=True),
        sa.Column("retention_policy_id", sa.String(length=36), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verification_result", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["retention_policy_id"],
            ["backup_retention_policies.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_backups_workspace", "backups", ["workspace_id"], unique=False
    )
    op.create_index(
        "ix_backups_workspace_status",
        "backups",
        ["workspace_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_backups_workspace_type",
        "backups",
        ["workspace_id", "backup_type"],
        unique=False,
    )
    op.create_index(
        "ix_backups_created_at", "backups", ["created_at"], unique=False
    )

    op.create_table(
        "backup_restore_verifications",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("backup_id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["backup_id"], ["backups.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_backup_restore_verifications_backup",
        "backup_restore_verifications",
        ["backup_id"],
        unique=False,
    )
    op.create_index(
        "ix_backup_restore_verifications_workspace",
        "backup_restore_verifications",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_backup_restore_verifications_status",
        "backup_restore_verifications",
        ["workspace_id", "status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_backup_restore_verifications_status",
        table_name="backup_restore_verifications",
    )
    op.drop_index(
        "ix_backup_restore_verifications_workspace",
        table_name="backup_restore_verifications",
    )
    op.drop_index(
        "ix_backup_restore_verifications_backup",
        table_name="backup_restore_verifications",
    )
    op.drop_table("backup_restore_verifications")
    op.drop_index("ix_backups_created_at", table_name="backups")
    op.drop_index("ix_backups_workspace_type", table_name="backups")
    op.drop_index("ix_backups_workspace_status", table_name="backups")
    op.drop_index("ix_backups_workspace", table_name="backups")
    op.drop_table("backups")
    op.drop_index(
        "ix_backup_retention_policies_active",
        table_name="backup_retention_policies",
    )
    op.drop_index(
        "ix_backup_retention_policies_workspace",
        table_name="backup_retention_policies",
    )
    op.drop_table("backup_retention_policies")
