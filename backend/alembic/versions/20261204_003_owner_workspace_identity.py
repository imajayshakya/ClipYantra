"""Owner authentication and durable submitter identity.

Backfills workspaces referenced by existing rows, never invents user ownership.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261204_003"
down_revision: Union[str, None] = "20261129_002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        bind.exec_driver_sql("PRAGMA foreign_keys=OFF")
    try:
        op.create_table(
            "users",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("email", sa.String(320), nullable=False),
            sa.Column("password_hash", sa.String(255), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("email", name="uq_users_email"),
        )
        op.create_table(
            "workspaces",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("name", sa.String(200), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_table(
            "workspace_members",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("workspace_id", sa.String(36), nullable=False),
            sa.Column("user_id", sa.String(36), nullable=False),
            sa.Column("role", sa.String(16), nullable=False, server_default="owner"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.UniqueConstraint("workspace_id", "user_id", name="uq_workspace_member"),
            sa.CheckConstraint("role = 'owner'", name="ck_workspace_member_owner"),
        )
        bind.exec_driver_sql(
            """INSERT INTO workspaces (id, name, created_at, updated_at)
               SELECT DISTINCT workspace_id, 'Migrated workspace', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
               FROM source_videos"""
        )
        bind.exec_driver_sql(
            """INSERT INTO workspaces (id, name, created_at, updated_at)
               SELECT DISTINCT p.workspace_id, 'Migrated workspace', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
               FROM processing_jobs p
               LEFT JOIN workspaces w ON w.id = p.workspace_id WHERE w.id IS NULL"""
        )
        with op.batch_alter_table("source_videos") as batch:
            batch.create_foreign_key("fk_source_workspace", "workspaces", ["workspace_id"], ["id"])
        with op.batch_alter_table("processing_jobs") as batch:
            batch.add_column(sa.Column("submitted_by_user_id", sa.String(36), nullable=True))
            batch.create_foreign_key("fk_job_workspace", "workspaces", ["workspace_id"], ["id"])
            batch.create_foreign_key(
                "fk_job_submitter", "users", ["submitted_by_user_id"], ["id"]
            )
            batch.create_index(
                "ix_processing_jobs_state_owner", ["status", "submitted_by_user_id"]
            )
    finally:
        if bind.dialect.name == "sqlite":
            bind.exec_driver_sql("PRAGMA foreign_keys=ON")


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        bind.exec_driver_sql("PRAGMA foreign_keys=OFF")
    try:
        with op.batch_alter_table("processing_jobs") as batch:
            batch.drop_index("ix_processing_jobs_state_owner")
            batch.drop_constraint("fk_job_submitter", type_="foreignkey")
            batch.drop_constraint("fk_job_workspace", type_="foreignkey")
            batch.drop_column("submitted_by_user_id")
        with op.batch_alter_table("source_videos") as batch:
            batch.drop_constraint("fk_source_workspace", type_="foreignkey")
        op.drop_table("workspace_members")
        op.drop_table("workspaces")
        op.drop_table("users")
    finally:
        if bind.dialect.name == "sqlite":
            bind.exec_driver_sql("PRAGMA foreign_keys=ON")
