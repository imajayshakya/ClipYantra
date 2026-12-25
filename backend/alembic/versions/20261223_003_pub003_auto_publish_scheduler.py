"""PUB-003: Automatic & Hybrid Publishing, Cron Scheduler.

Revision ID: 20261223_003
Revises: 20261223_002
Create Date: 2026-12-23

"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "20261223_003"
down_revision: str = "20261223_002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


def upgrade() -> None:
    # publishing_schedules table
    op.create_table(
        "publishing_schedules",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("clip_version_id", sa.String(length=36), nullable=True),
        sa.Column("social_account_id", sa.String(length=36), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("cron_expression", sa.String(length=64), nullable=False),
        sa.Column("recurrence_count", sa.Integer(), nullable=True),
        sa.Column("next_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("state", sa.String(length=16), nullable=False, default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["clip_version_id"],
            ["renders.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["social_account_id"],
            ["social_accounts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_publishing_schedules_workspace", "publishing_schedules", ["workspace_id"], unique=False
    )
    op.create_index(
        "ix_publishing_schedules_state", "publishing_schedules", ["state"], unique=False
    )
    op.create_index(
        "ix_publishing_schedules_next_run", "publishing_schedules", ["next_run_at"], unique=False
    )
    op.create_index(
        "ix_publishing_schedules_social_account",
        "publishing_schedules",
        ["social_account_id"],
        unique=False,
    )

    # publishing_policy_rules table
    op.create_table(
        "publishing_policy_rules",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("policy_id", sa.String(length=36), nullable=False),
        sa.Column("condition_type", sa.String(length=64), nullable=False),
        sa.Column("condition_value", sa.String(length=255), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False, default=0),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["policy_id"],
            ["publishing_policies.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_publishing_policy_rules_policy",
        "publishing_policy_rules",
        ["policy_id"],
        unique=False,
    )
    op.create_index(
        "ix_publishing_policy_rules_condition",
        "publishing_policy_rules",
        ["condition_type"],
        unique=False,
    )

    # Add auto_publish_rules JSONB column to publishing_policies
    op.add_column(
        "publishing_policies",
        sa.Column("auto_publish_rules", sa.JSON(), nullable=False),
    )

    # Add recurrence_id FK to scheduled_posts
    op.add_column(
        "scheduled_posts",
        sa.Column("recurrence_id", sa.String(length=36), nullable=True),
    )
    op.create_index(
        "ix_scheduled_posts_recurrence",
        "scheduled_posts",
        ["recurrence_id"],
        unique=False,
    )
    op.create_foreign_key(
        "fk_scheduled_posts_recurrence_id",
        "scheduled_posts",
        "publishing_schedules",
        ["recurrence_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_scheduled_posts_recurrence_id", "scheduled_posts", type_="foreignkey"
    )
    op.drop_index("ix_scheduled_posts_recurrence", table_name="scheduled_posts")
    op.drop_column("scheduled_posts", "recurrence_id")
    op.drop_column("publishing_policies", "auto_publish_rules")
    op.drop_table("publishing_policy_rules")
    op.drop_table("publishing_schedules")
