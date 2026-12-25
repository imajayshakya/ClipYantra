"""MON-001: Create alert_rule and alert_trigger tables.

Revision ID: 20261225_001_mon001
Revises: 20261225_001
Create Date: 2026-12-25

"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "20261225_001_mon001"
down_revision: str | Sequence[str] | None = "20261225_001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


def upgrade() -> None:
    op.create_table(
        "alert_rule",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("metric", sa.String(length=128), nullable=False),
        sa.Column("condition", sa.String(length=32), nullable=False),
        sa.Column("threshold", sa.Float(), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False, server_default="warning"),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notification_channels", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_alert_rule_workspace", "alert_rule", ["workspace_id"], unique=False
    )
    op.create_index(
        "ix_alert_rule_metric", "alert_rule", ["metric"], unique=False
    )
    op.create_index(
        "ix_alert_rule_enabled", "alert_rule", ["enabled"], unique=False
    )

    op.create_table(
        "alert_trigger",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("rule_id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("metric_value", sa.Float(), nullable=False),
        sa.Column("fired_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notification_sent", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.ForeignKeyConstraint(
            ["rule_id"], ["alert_rule.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_alert_trigger_rule", "alert_trigger", ["rule_id"], unique=False
    )
    op.create_index(
        "ix_alert_trigger_workspace", "alert_trigger", ["workspace_id"], unique=False
    )
    op.create_index(
        "ix_alert_trigger_fired_at", "alert_trigger", ["fired_at"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_alert_trigger_fired_at", table_name="alert_trigger")
    op.drop_index("ix_alert_trigger_workspace", table_name="alert_trigger")
    op.drop_index("ix_alert_trigger_rule", table_name="alert_trigger")
    op.drop_table("alert_trigger")
    op.drop_index("ix_alert_rule_enabled", table_name="alert_rule")
    op.drop_index("ix_alert_rule_metric", table_name="alert_rule")
    op.drop_index("ix_alert_rule_workspace", table_name="alert_rule")
    op.drop_table("alert_rule")
