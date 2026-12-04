"""Create durable processing jobs and their dispatch outbox."""

import sqlalchemy as sa

from alembic import op

revision = "20261129_001"
down_revision = "84845e49c21c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    timestamp = sa.DateTime(timezone=True)
    op.create_table(
        "processing_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(36), nullable=False),
        sa.Column("job_kind", sa.String(64), nullable=False),
        sa.Column("identity_hash", sa.String(64), nullable=False),
        sa.Column("source_video_id", sa.String(36), sa.ForeignKey("source_videos.id")),
        sa.Column("status", sa.String(32), nullable=False, server_default="queued"),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("current_stage", sa.String(64)),
        sa.Column("progress_percent", sa.Integer()),
        sa.Column("error", sa.JSON(none_as_null=True)),
        sa.Column("lease_owner", sa.String(128)),
        sa.Column("lease_until", timestamp),
        sa.Column("created_at", timestamp, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", timestamp, nullable=False, server_default=sa.func.now()),
        sa.Column("started_at", timestamp),
        sa.Column("completed_at", timestamp),
        sa.UniqueConstraint("workspace_id", "job_kind", "identity_hash", name="uq_job_identity"),
        sa.CheckConstraint("length(identity_hash) = 64", name="ck_job_identity_length"),
        sa.CheckConstraint("attempt_count >= 0", name="ck_job_attempts"),
        sa.CheckConstraint("progress_percent BETWEEN 0 AND 100", name="ck_job_progress"),
    )
    op.create_table(
        "outbox_events",
        sa.Column("event_id", sa.String(36), primary_key=True),
        sa.Column("aggregate_type", sa.String(32), nullable=False, server_default="processing_job"),
        sa.Column(
            "aggregate_id", sa.String(36), sa.ForeignKey("processing_jobs.id"), nullable=False
        ),
        sa.Column("event_type", sa.String(64), nullable=False, server_default="job.dispatch"),
        sa.Column("payload", sa.JSON(none_as_null=True), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("next_attempt_at", timestamp, nullable=False, server_default=sa.func.now()),
        sa.Column("last_error", sa.Text()),
        sa.Column("lease_owner", sa.String(128)),
        sa.Column("lease_until", timestamp),
        sa.Column("created_at", timestamp, nullable=False, server_default=sa.func.now()),
        sa.Column("published_at", timestamp),
        sa.UniqueConstraint("aggregate_id", "event_type", name="uq_outbox_aggregate_event"),
        sa.CheckConstraint("attempt_count >= 0", name="ck_outbox_attempts"),
    )
    op.create_index("ix_outbox_due", "outbox_events", ["status", "next_attempt_at"])


def downgrade() -> None:
    op.drop_table("outbox_events")
    op.drop_table("processing_jobs")
