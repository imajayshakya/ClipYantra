"""Distinguish source originals from derived keyframes and journal staged objects."""

import sqlalchemy as sa

from alembic import op

revision = "20261129_002"
down_revision = "20261129_001"
branch_labels = None
depends_on = None


def _guard_rebuild() -> None:
    bind = op.get_bind()
    # Alembic batch mode drops and recreates media_assets. Never allow SQLite to
    # cascade that temporary drop to existing scenes or source pointers.
    if bind.dialect.name == "sqlite" and bind.exec_driver_sql("PRAGMA foreign_keys").scalar():
        raise RuntimeError("Use an offline SQLite migration connection with foreign_keys OFF")


def upgrade() -> None:
    _guard_rebuild()
    bind = op.get_bind()
    ambiguous = bind.execute(
        sa.text("""
        SELECT 1 FROM media_assets m LEFT JOIN source_videos s ON s.id = m.source_id
        WHERE s.id IS NULL OR m.workspace_id <> s.workspace_id
           OR (s.media_asset_id IS NOT NULL AND s.media_asset_id <> m.id)
           OR lower(m.container) IN ('jpg','jpeg','png') OR m.duration_ms <= 0
           OR EXISTS (SELECT 1 FROM scenes f WHERE f.keyframe_asset_id = m.id)
           OR EXISTS (SELECT 1 FROM source_videos other
                      WHERE other.media_asset_id = m.id AND other.id <> m.source_id)
        LIMIT 1
    """)
    ).first()
    if ambiguous:
        raise RuntimeError("Ambiguous historical media asset: reconcile before keyframe migration")
    with op.batch_alter_table("media_assets") as batch:
        batch.drop_constraint("uq_media_assets_source", type_="unique")
        batch.add_column(
            sa.Column("asset_role", sa.String(16), nullable=False, server_default="original")
        )
        batch.create_check_constraint(
            "ck_media_assets_role", "asset_role IN ('original', 'keyframe')"
        )
    where = sa.text("asset_role = 'original'")
    op.create_index(
        "uq_media_assets_original_source",
        "media_assets",
        ["source_id"],
        unique=True,
        sqlite_where=where,
        postgresql_where=where,
    )
    op.create_table(
        "keyframe_cleanup",
        sa.Column("storage_key", sa.Text(), primary_key=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )


def downgrade() -> None:
    _guard_rebuild()
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        bind.exec_driver_sql("LOCK TABLE keyframe_cleanup, media_assets IN ACCESS EXCLUSIVE MODE")
    if (
        bind.execute(
            sa.text("SELECT 1 FROM media_assets WHERE asset_role <> 'original' LIMIT 1")
        ).first()
        or bind.execute(sa.text("SELECT 1 FROM keyframe_cleanup LIMIT 1")).first()
    ):
        raise RuntimeError("Cannot downgrade while derived assets or cleanup intents exist")
    op.drop_index("uq_media_assets_original_source", table_name="media_assets")
    with op.batch_alter_table("media_assets") as batch:
        batch.drop_constraint("ck_media_assets_role", type_="check")
        batch.drop_column("asset_role")
        batch.create_unique_constraint("uq_media_assets_source", ["source_id"])
    op.drop_table("keyframe_cleanup")
