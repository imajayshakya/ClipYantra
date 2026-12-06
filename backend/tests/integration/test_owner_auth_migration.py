"""CR-ING-004-OWNER-AUTH-v1: migration preservation and unique memberships."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

BACKEND = Path(__file__).resolve().parents[2]
PARENT = "20261129_002"
REVISION = "20261204_003"


def test_owner_auth_migration_round_trip_preserves_sources(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'owner-auth.db'}")
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND / "alembic"))
    try:
        with engine.begin() as conn:
            config.attributes["connection"] = conn
            command.upgrade(config, PARENT)
        with engine.begin() as conn:
            conn.exec_driver_sql(
                "INSERT INTO source_videos (id, workspace_id, title, source_type, status, "
                "original_metadata, created_at, updated_at) VALUES "
                "('source', 'legacy-workspace', 'Preserved', 'local_upload', 'created', "
                "'{}', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
            conn.exec_driver_sql(
                "INSERT INTO source_videos (id, workspace_id, title, source_type, status, "
                "original_metadata, created_at, updated_at) VALUES "
                "('other', 'other-workspace', 'Preserved', 'local_upload', 'created', "
                "'{}', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
            before = (
                conn.exec_driver_sql("SELECT * FROM source_videos ORDER BY id").mappings().all()
            )
        with engine.begin() as conn:
            config.attributes["connection"] = conn
            command.upgrade(config, REVISION)
        schema = inspect(engine)
        assert {"users", "workspaces", "workspace_members"} <= set(schema.get_table_names())
        assert schema.get_unique_constraints("workspace_members")[0]["column_names"] == [
            "workspace_id",
            "user_id",
        ]
        with engine.begin() as conn:
            assert (
                conn.exec_driver_sql("SELECT * FROM source_videos ORDER BY id").mappings().all()
                == before
            )
            assert conn.exec_driver_sql(
                "SELECT id FROM workspaces ORDER BY id"
            ).scalars().all() == ["legacy-workspace", "other-workspace"]
            assert conn.exec_driver_sql("SELECT COUNT(*) FROM users").scalar_one() == 0
            assert (
                conn.exec_driver_sql("SELECT submitted_by_user_id FROM processing_jobs").all() == []
            )
            conn.execute(text("PRAGMA foreign_keys=ON"))
            conn.exec_driver_sql(
                "INSERT INTO users (id, email, password_hash, is_active, created_at, updated_at) "
                "VALUES ('owner', 'owner@example.test', 'synthetic-hash', TRUE, "
                "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
            conn.exec_driver_sql(
                "INSERT INTO workspace_members "
                "(id, workspace_id, user_id, role, is_active, created_at) VALUES "
                "('member', 'legacy-workspace', 'owner', 'owner', TRUE, CURRENT_TIMESTAMP)"
            )
            with pytest.raises(IntegrityError):
                conn.exec_driver_sql(
                    "INSERT INTO workspace_members "
                    "(id, workspace_id, user_id, role, is_active, created_at) VALUES "
                    "('duplicate', 'legacy-workspace', 'owner', 'owner', TRUE, "
                    "CURRENT_TIMESTAMP)"
                )
            with pytest.raises(IntegrityError):
                conn.exec_driver_sql(
                    "INSERT INTO workspace_members "
                    "(id, workspace_id, user_id, role, is_active, created_at) VALUES "
                    "('non-owner', 'other-workspace', 'owner', 'member', TRUE, "
                    "CURRENT_TIMESTAMP)"
                )
        with engine.begin() as conn:
            config.attributes["connection"] = conn
            command.downgrade(config, PARENT)
        with engine.begin() as conn:
            assert (
                conn.exec_driver_sql("SELECT * FROM source_videos ORDER BY id").mappings().all()
                == before
            )
        assert not {"users", "workspaces", "workspace_members"} & set(
            inspect(engine).get_table_names()
        )
        with engine.begin() as conn:
            config.attributes["connection"] = conn
            command.upgrade(config, REVISION)
        with engine.begin() as conn:
            assert (
                conn.exec_driver_sql("SELECT * FROM source_videos ORDER BY id").mappings().all()
                == before
            )
            assert conn.exec_driver_sql("SELECT COUNT(*) FROM workspace_members").scalar_one() == 0
    finally:
        engine.dispose()
