"""Exercise JOB-001 against actual Alembic revisions, never create_all or a shared DB."""

from pathlib import Path
from uuid import UUID

import pytest
from alembic.config import Config
from sqlalchemy import Connection, create_engine, insert, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from alembic import command
from app.db.base import Base

PARENT = "84845e49c21c"
REVISION = "20261129_001"
BACKEND = Path(__file__).resolve().parents[2]


def legacy_rows(conn: Connection):
    """Capture each complete historical row, including the foreign keys and timestamps."""
    return (
        conn.exec_driver_sql("SELECT * FROM source_videos").mappings().one(),
        conn.exec_driver_sql("SELECT * FROM media_assets").mappings().one(),
        conn.exec_driver_sql("SELECT * FROM scenes").mappings().one(),
    )


@pytest.mark.parametrize("seeded", [False, True], ids=["clean", "seeded"])
def test_job_outbox_round_trip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, seeded: bool):
    path = (tmp_path / "migration.db").as_posix()
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{path}")
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND / "alembic"))
    command.upgrade(config, PARENT)
    engine = create_engine(f"sqlite:///{path}")
    try:
        original_tables = set(inspect(engine).get_table_names())
        if seeded:
            # Seed the historical schema, not a potentially newer ORM entity.
            with engine.begin() as conn:
                conn.exec_driver_sql(
                    "INSERT INTO source_videos (id, workspace_id, title, source_type, status, "
                    "original_metadata, created_at, updated_at) VALUES "
                    "('legacy', 'w', 'keep', 'upload', 'created', '{}', "
                    "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )

                conn.exec_driver_sql(
                    "INSERT INTO media_assets (id, source_id, workspace_id, storage_key, checksum, "
                    "container, video_codec, duration_ms, width, height, created_at, updated_at) "
                    "VALUES ('asset', 'legacy', 'w', 'legacy.mp4', ?, 'mp4', 'h264', 3000, "
                    "1920, 1080, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
                    ("b" * 64,),
                )
                conn.exec_driver_sql(
                    "UPDATE source_videos SET media_asset_id = 'asset' WHERE id = 'legacy'"
                )
                conn.exec_driver_sql(
                    "INSERT INTO scenes (id, media_asset_id, start_ms, end_ms) "
                    "VALUES ('scene', 'asset', 500, 2000)"
                )
                expected_rows = legacy_rows(conn)

        command.upgrade(config, REVISION)
        schema = inspect(engine)
        assert set(schema.get_table_names()) == original_tables | {
            "processing_jobs",
            "outbox_events",
        }
        assert ["status", "next_attempt_at"] in [
            i["column_names"] for i in schema.get_indexes("outbox_events")
        ]
        key = {"workspace_id": "w", "job_kind": "scene_detection", "identity_hash": "a" * 64}
        with Session(engine) as db, db.begin():
            db.connection().exec_driver_sql("PRAGMA foreign_keys=ON")
            if seeded:
                assert legacy_rows(db.connection()) == expected_rows
            # Bind tables reflected at this revision: newer ORM columns must not leak
            # into historical migration assertions.
            from sqlalchemy import MetaData, Table
            revision_schema = MetaData()
            jobs = Table("processing_jobs", revision_schema, autoload_with=db.connection())
            events = Table("outbox_events", revision_schema, autoload_with=db.connection())
            job = str(UUID(int=0))
            db.execute(insert(jobs).values(id=job, **key))
            assert str(UUID(job)) == job
            row = db.execute(jobs.select()).mappings().one()
            assert (row["status"], row["priority"], row["attempt_count"], row["progress_percent"]) == (
                "queued",
                0,
                0,
                None,
            )
            event_id = str(UUID(int=1))
            db.execute(insert(events).values(event_id=event_id, aggregate_id=job, payload={"version": 1}))
            assert str(UUID(event_id)) == event_id
            event = db.execute(events.select()).mappings().one()
            assert (event["aggregate_type"], event["event_type"], event["status"], event["attempt_count"]) == (
                "processing_job",
                "job.dispatch",
                "pending",
                0,
            )
            assert event["next_attempt_at"] is not None and event["created_at"] is not None
            assert (
                event["published_at"]
                is event["lease_owner"]
                is event["lease_until"]
                is event["last_error"]
                is None
            )
            for invalid in (
                insert(jobs).values(**key),
                insert(jobs).values(**(key | {"identity_hash": "short"})),
                insert(events).values(aggregate_id=job, payload={}),
                insert(events).values(aggregate_id="missing", payload={}),
            ):
                with pytest.raises(IntegrityError), db.begin_nested():
                    db.execute(invalid)

        command.downgrade(config, PARENT)
        assert set(inspect(engine).get_table_names()) == original_tables
        if seeded:
            with engine.connect() as conn:
                assert legacy_rows(conn) == expected_rows
    finally:
        engine.dispose()
