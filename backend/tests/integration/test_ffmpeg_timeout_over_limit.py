"""Real FFmpeg/FFprobe timeout evidence for ING-004 §8 and NFR-008."""

import os
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.core.config import load_settings
from app.db.models import ProcessingJob, Scene
from app.services import scene_detection_job as worker
from app.services.keyframe_extractor import KeyframeExtractor
from app.services.scene_detector import SceneDetector
from tests.integration.ffmpeg_resource_fixtures import (
    local_stalled_media,
    real_worker,
    stalled_media,
)


def _ffmpeg_available() -> bool:
    try:
        for executable in ("ffmpeg", "ffprobe"):
            subprocess.run([executable, "-version"], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


pytestmark = pytest.mark.skipif(
    not _ffmpeg_available(), reason="Real FFmpeg and FFprobe executables are required"
)


def _settings(monkeypatch: pytest.MonkeyPatch, module: str, **limits: int) -> None:
    settings = load_settings(env_file=None).model_copy(update=limits)
    monkeypatch.setattr(f"{module}.get_settings", lambda: settings)


def test_scene_detection_ffmpeg_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    _settings(monkeypatch, "app.services.scene_detector", ffmpeg_detection_timeout_seconds=1)
    detector = SceneDetector()
    monkeypatch.setattr(detector, "get_video_duration_ms", lambda _path: 2000)

    with stalled_media() as source, pytest.raises(subprocess.TimeoutExpired) as caught:
        detector.detect_scenes(source)
    assert caught.value.timeout == 1
    assert caught.value.cmd[0].endswith("ffmpeg")


def test_keyframe_ffmpeg_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    _settings(monkeypatch, "app.services.keyframe_extractor", ffmpeg_keyframe_timeout_seconds=1)
    extractor = KeyframeExtractor()
    monkeypatch.setattr(extractor, "get_video_dimensions", lambda _path: (320, 240))

    with stalled_media() as source, pytest.raises(subprocess.TimeoutExpired) as caught:
        extractor.extract_keyframe(source, 1000)
    assert caught.value.timeout == 1
    assert caught.value.cmd[0].endswith("ffmpeg")


@pytest.mark.parametrize(
    ("module", "service_type", "method"),
    [
        ("app.services.scene_detector", SceneDetector, "get_video_duration_ms"),
        ("app.services.keyframe_extractor", KeyframeExtractor, "get_video_dimensions"),
    ],
)
def test_ffprobe_timeout(
    monkeypatch: pytest.MonkeyPatch, module: str, service_type: type, method: str
) -> None:
    _settings(monkeypatch, module, ffmpeg_probe_timeout_seconds=1)
    service = service_type()
    with stalled_media() as source, pytest.raises(subprocess.TimeoutExpired) as caught:
        getattr(service, method)(source)
    assert caught.value.timeout == 1
    assert caught.value.cmd[0].endswith("ffprobe")


@pytest.mark.skipif(os.name != "posix", reason="Local FIFO media requires POSIX")
@pytest.mark.parametrize(
    ("executable", "limits", "timeout"),
    [
        ("ffprobe", {"ffmpeg_probe_timeout_seconds": 1}, 1),
        ("ffmpeg", {"ffmpeg_detection_timeout_seconds": 1}, 1),
    ],
)
def test_worker_timeout_records_failure_without_scenes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    executable: str,
    limits: dict[str, int],
    timeout: int,
) -> None:
    if executable == "ffmpeg":
        # Isolate the FFmpeg stage; its child process and timeout remain real.
        monkeypatch.setattr(SceneDetector, "get_video_duration_ms", lambda _self, _path: 2000)
    with (
        local_stalled_media(tmp_path),
        real_worker(
            tmp_path,
            monkeypatch,
            create_media=False,
            **limits,
        ) as (sessions, job_id, event_id),
    ):
        with pytest.raises(worker.RetryAnalysis) as caught:
            worker._consume(sessions, job_id, event_id)
        assert isinstance(caught.value.__cause__, subprocess.TimeoutExpired)
        assert caught.value.__cause__.cmd[0].endswith(executable)
        assert caught.value.__cause__.timeout == timeout
        with sessions() as db:
            job = db.get(ProcessingJob, job_id)
            assert job is not None
            assert job.status == "retrying"
            assert job.attempt_count == 1
            assert job.current_stage == "failed"
            assert job.error == {"code": "scene_detection_failed"}
            assert job.lease_owner is None and job.lease_until is None
            assert db.scalar(select(func.count(Scene.id))) == 0
