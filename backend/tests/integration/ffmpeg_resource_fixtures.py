"""Real-subprocess fixtures for the ING-004 resource-limit checks."""

import os
import socket
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from app.db.job_repository import JobRepository
from app.db.models import (
    MediaAsset,
    OutboxEvent,
    SourceRecord,
    SourceRights,
    User,
    Workspace,
    WorkspaceMember,
)
from app.schemas.scene import SceneDetectionRequest
from celery import Celery
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker


@contextmanager
def stalled_media() -> Iterator[str]:
    """Provide a connected FFmpeg input whose server never sends media bytes."""
    with socket.socket() as server:
        server.settimeout(5)
        server.bind(("127.0.0.1", 0))
        server.listen()
        connections: list[socket.socket] = []
        try:
            yield f"tcp://127.0.0.1:{server.getsockname()[1]}"
        except subprocess.TimeoutExpired as error:
            # A queued connection does not depend on a helper thread being scheduled.
            connection, _ = server.accept()
            connections.append(connection)
            raise AssertionError(
                f"{Path(error.cmd[0]).name} connected but did not stall: {error.stderr!r}"
            ) from error
        finally:
            for connection in connections:
                connection.shutdown(socket.SHUT_RDWR)
                connection.close()
        connection, _ = server.accept()
        connections.append(connection)


@contextmanager
def local_stalled_media(tmp_path: Path) -> Iterator[Path]:
    """A POSIX FIFO is a real stored-media path that blocks before producing bytes."""
    if os.name != "posix":
        pytest.skip("Local FIFO media requires POSIX")
    path = tmp_path / "input.mp4"
    os.mkfifo(path)
    yield path


@contextmanager
def real_worker(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    media_path: Path | None = None,
    create_media: bool = True,
    **limits: int,
) -> Iterator[tuple[sessionmaker[Session], str, str]]:
    """Reserve an authorized job through its durable repository contract."""
    engine = create_engine(f"sqlite:///{tmp_path / 'scenes_resource.db'}")
    root = Path(__file__).resolve().parents[2]
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "alembic"))
    with engine.begin() as connection:
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "head")
    sessions = sessionmaker(engine)
    try:
        with sessions.begin() as db:
            db.add_all(
                [
                    Workspace(id="one", name="Fixture Workspace"),
                    User(
                        id="fixture-owner",
                        email="resource-fixture@example.com",
                        password_hash="synthetic-not-a-login-credential",
                    ),
                    WorkspaceMember(workspace_id="one", user_id="fixture-owner", role="owner"),
                ]
            )
            db.execute(
                SourceRecord.__table__.insert().values(
                    id="source",
                    workspace_id="one",
                    title="Synthetic",
                    source_type="local_upload",
                )
            )
            db.add(SourceRights(source_id="source", rights_declaration="owned"))
            db.add(
                MediaAsset(
                    id="asset",
                    source_id="source",
                    workspace_id="one",
                    storage_key=str(media_path) if media_path is not None else "input.mp4",
                    checksum="0" * 64,
                    container="mp4",
                    video_codec="h264",
                    width=320,
                    height=240,
                    duration_ms=2000,
                    asset_role="original",
                )
            )
        if media_path is None and create_media:
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc=duration=2:size=320x240:rate=30",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "ultrafast",
                    str(tmp_path / "input.mp4"),
                ],
                capture_output=True,
                check=True,
                timeout=30,
            )
        job_id, _ = JobRepository(sessions).reserve_detection(
            "one",
            "asset",
            SceneDetectionRequest(extract_keyframes=False),
            submitted_by_user_id="fixture-owner",
        )
        with sessions() as db:
            event_id = db.scalar(
                select(OutboxEvent.event_id).where(OutboxEvent.aggregate_id == job_id)
            )
        test_celery = Celery(
            "test-scene-worker-resource",
            broker="memory://",
            backend="cache+memory://",
            include=["app.services.scene_detection_job"],
        )
        test_celery.conf.task_default_queue = "clipyantra.processing.v1"
        test_celery.conf.task_always_eager = True
        test_celery.conf.task_eager_propagates = True
        test_celery.conf.task_store_eager_result = True
        Celery.set_current(test_celery)

        from app.core.config import load_settings
        from app.services import scene_detection_job as worker

        settings = load_settings(env_file=None).model_copy(
            update={
                "storage_backend": "local",
                "storage_local_root": str(tmp_path),
                "celery_broker_url": "memory://",
                "celery_result_backend": "cache+memory://",
                **limits,
            }
        )
        for module in (
            "app.core.config",
            "app.services.scene_detection_job",
            "app.services.scene_detector",
            "app.services.keyframe_extractor",
        ):
            monkeypatch.setattr(f"{module}.get_settings", lambda: settings)
        monkeypatch.setattr(worker, "get_sync_session_factory", lambda: sessions)
        monkeypatch.setattr("app.dispatch_outbox.get_sync_session_factory", lambda: sessions)
        yield sessions, job_id, event_id
    finally:
        engine.dispose()
