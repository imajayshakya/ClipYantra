"""PUB-002: Publish tables (scheduled_posts, publishing_attempts, platform_posts).

Revision ID: 20261223_002
Revises: 20261223_001
Create Date: 2026-12-23

"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "20261223_002"
down_revision: str = "20261223_001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


def upgrade() -> None:
    # scheduled_posts table
    op.create_table(
        "scheduled_posts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("clip_version_id", sa.String(length=36), nullable=True),
        sa.Column("social_account_id", sa.String(length=36), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("state", sa.String(length=32), nullable=False, default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["social_account_id"],
            ["social_accounts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_scheduled_posts_workspace", "scheduled_posts", ["workspace_id"], unique=False)
    op.create_index("ix_scheduled_posts_state", "scheduled_posts", ["state"], unique=False)
    op.create_index("ix_scheduled_posts_due_at", "scheduled_posts", ["due_at"], unique=False)
    op.create_index("ix_scheduled_posts_social_account", "scheduled_posts", ["social_account_id"], unique=False)

    # publishing_attempts table
    op.create_table(
        "publishing_attempts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("scheduled_post_id", sa.String(length=36), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=True),
        sa.Column("response_ref", sa.String(length=255), nullable=True),
        sa.Column("state", sa.String(length=32), nullable=False, default="pending"),
        sa.Column("retries", sa.Integer(), nullable=False, default=0),
        sa.Column("error", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["scheduled_post_id"],
            ["scheduled_posts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key", name="uq_publishing_attempts_idempotency_key"),
    )
    op.create_index("ix_publishing_attempts_scheduled_post", "publishing_attempts", ["scheduled_post_id"], unique=False)
    op.create_index("ix_publishing_attempts_idempotency_key", "publishing_attempts", ["idempotency_key"], unique=True)

    # platform_posts table
    op.create_table(
        "platform_posts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("scheduled_post_id", sa.String(length=36), nullable=False),
        sa.Column("external_post_id", sa.String(length=255), nullable=False),
        sa.Column("permalink", sa.String(length=1024), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["scheduled_post_id"],
            ["scheduled_posts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_platform_posts_scheduled_post", "platform_posts", ["scheduled_post_id"], unique=False)
    op.create_index("ix_platform_posts_external_id", "platform_posts", ["external_post_id"], unique=False)


def downgrade() -> None:
    op.drop_table("platform_posts")
    op.drop_table("publishing_attempts")
    op.drop_table("scheduled_posts")
