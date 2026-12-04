"""R2 migration guards must run before any destructive DDL."""

from pathlib import Path

import pytest
from alembic.config import Config
from celery import Celery
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from alembic import command
from app.db.models import KeyframeCleanup, MediaAsset, Scene
from app.db.source_repository import SourceRepository

# Use shared fixtures from conftest
from tests.integration.conftest import client_for


def test_upgrade_preserves_original_and_refuses_unsafe_downgrade(
    seeded: tuple[Session, TestClient, Celery],
) -> None:
    sessions, client, test_celery = seeded
    engine = sessions.kw["bind"]
    root = Path(__file__).resolve().parents[2]

    def migrate(up: bool) -> None:
        cfg = Config(str(root / "alembic.ini"))
        cfg.set_main_option("script_location", str(root / "alembic"))
        with engine.begin() as conn:
            cfg.attributes["connection"] = conn
            if up:
                command.upgrade(cfg, "20261129_002")
            else:
                command.downgrade(cfg, "20261129_001")

    with sessions.begin() as db:
        db.execute(text("UPDATE source_videos SET media_asset_id='asset' WHERE id='source'"))
        db.add(Scene(id="scene", media_asset_id="asset", start_ms=0, end_ms=1000))

    def snapshot() -> tuple:
        with engine.connect() as conn:
            return tuple(
                conn.execute(text(stmt)).all()
                for stmt in [
                    "SELECT id,source_id,storage_key,checksum FROM media_assets ORDER BY id",
                    "SELECT id,media_asset_id FROM source_videos",
                    "SELECT id,media_asset_id,keyframe_asset_id FROM scenes",
                ]
            )

    before = snapshot()
    migrate(False)
    assert snapshot() == before
    with engine.begin() as conn:
        conn.execute(text("UPDATE scenes SET keyframe_asset_id='asset' WHERE id='scene'"))
    with pytest.raises(RuntimeError, match="Ambiguous historical"):
        migrate(True)
    assert "asset_role" not in [x["name"] for x in inspect(engine).get_columns("media_assets")]
    with engine.begin() as conn:
        conn.execute(text("UPDATE scenes SET keyframe_asset_id=NULL WHERE id='scene'"))
    migrate(True)
    assert snapshot() == before

    def asset(role: str) -> MediaAsset:
        return MediaAsset(
            asset_role=role,
            source_id="source",
            workspace_id="one",
            storage_key="new",
            checksum="0" * 64,
            container="jpeg",
            video_codec="jpeg",
            width=16,
            height=16,
            duration_ms=0,
        )

    with pytest.raises(IntegrityError), sessions.begin() as db:
        db.add(asset("original"))
    with sessions.begin() as db:
        db.add_all([asset("keyframe"), asset("keyframe")])
    assert SourceRepository(sessions).get_media_asset_by_source("source").id == "asset"
    with pytest.raises(RuntimeError, match="Cannot downgrade"):
        migrate(False)
    with sessions.begin() as db:
        assert db.query(MediaAsset).count() == 3
        db.query(MediaAsset).filter_by(asset_role="keyframe").delete()
        db.add(KeyframeCleanup(storage_key="pending"))
    with pytest.raises(RuntimeError, match="Cannot downgrade"):
        migrate(False)
    with sessions.begin() as db:
        db.delete(db.get_one(KeyframeCleanup, "pending"))
    migrate(False)
    assert snapshot() == before
