"""PUB-001: OAuth Account Connection tables.

Revision ID: 20261223_001
Revises: 20261218_002
Create Date: 2026-12-23

"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "20261223_001"
down_revision: str = "20261218_002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


def upgrade() -> None:
    # social_accounts table
    op.create_table(
        "social_accounts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("platform", sa.String(length=32), nullable=False),
        sa.Column("platform_account_id", sa.String(length=128), nullable=False),
        sa.Column("username", sa.String(length=255), nullable=False),
        sa.Column("scopes", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, default="connected"),
        sa.Column("connected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "workspace_id",
            "platform",
            "platform_account_id",
            name="uq_social_accounts_workspace_platform_account",
        ),
    )
    op.create_index(
        "ix_social_accounts_workspace",
        "social_accounts",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_social_accounts_platform",
        "social_accounts",
        ["platform"],
        unique=False,
    )
    op.create_index(
        "ix_social_accounts_status",
        "social_accounts",
        ["status"],
        unique=False,
    )

    # oauth_credentials table
    op.create_table(
        "oauth_credentials",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("social_account_id", sa.String(length=36), nullable=False),
        sa.Column("encrypted_token_ref", sa.Text(), nullable=False),
        sa.Column("token_type", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("scopes", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["social_account_id"],
            ["social_accounts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "social_account_id",
            name="uq_oauth_credentials_social_account",
        ),
    )
    op.create_index(
        "ix_oauth_credentials_social_account",
        "oauth_credentials",
        ["social_account_id"],
        unique=False,
    )
    op.create_index(
        "ix_oauth_credentials_expires_at",
        "oauth_credentials",
        ["expires_at"],
        unique=False,
    )

    # publishing_policies table
    op.create_table(
        "publishing_policies",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("mode", sa.String(length=16), nullable=False),
        sa.Column("auto_publish_enabled", sa.Boolean(), nullable=False, default=False),
        sa.Column("limits", sa.JSON(), nullable=False),
        sa.Column("thresholds", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["social_accounts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "account_id",
            "category",
            name="uq_publishing_policies_account_category",
        ),
    )
    op.create_index(
        "ix_publishing_policies_workspace",
        "publishing_policies",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_publishing_policies_account",
        "publishing_policies",
        ["account_id"],
        unique=False,
    )
    op.create_index(
        "ix_publishing_policies_category",
        "publishing_policies",
        ["category"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("publishing_policies")
    op.drop_table("oauth_credentials")
    op.drop_table("social_accounts")
