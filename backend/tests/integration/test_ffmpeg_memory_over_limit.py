"""Real POSIX RLIMIT_AS evidence for ING-004 §8 and NFR-008."""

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
from tests.integration.ffmpeg_resource_fixtures import real_worker

pytestmark = pytest.mark.skipif(
    os.name != "posix", reason="RLIMIT_AS enforcement requires a POSIX worker environment"
)


def _video(tmp_path: Path) -> Path:
    path = tmp_path / "input.mp4"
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
            str(path),
        ],
        capture_output=True,
        check=True,
        timeout=30,
    )
    return path


def _settings(monkeypatch: pytest.MonkeyPatch, module: str) -> None:
    settings = load_settings(env_file=None).model_copy(
        update={
            "ffmpeg_memory_limit_mb": 1,
            "ffmpeg_probe_timeout_seconds": 30,
            "ffmpeg_detection_timeout_seconds": 30,
            "ffmpeg_keyframe_timeout_seconds": 30,
        }
    )
    monkeypatch.setattr(f"{module}.get_settings", lambda: settings)


def test_detection_ffmpeg_exceeds_memory_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _settings(monkeypatch, "app.services.scene_detector")
    detector = SceneDetector()
    monkeypatch.setattr(detector, "get_video_duration_ms", lambda _path: 2000)
    with pytest.raises(RuntimeError) as caught:
        detector.detect_scenes(_video(tmp_path))
    message = str(caught.value)
    assert message.startswith("FFmpeg scene detection failed:")
    assert "failed to map segment from shared object" in message
    assert "libav" in message


def test_keyframe_ffmpeg_exceeds_memory_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _settings(monkeypatch, "app.services.keyframe_extractor")
    extractor = KeyframeExtractor()
    monkeypatch.setattr(extractor, "get_video_dimensions", lambda _path: (320, 240))
    with pytest.raises(RuntimeError) as caught:
        extractor.extract_keyframe(_video(tmp_path), 1000)
    message = str(caught.value)
    assert message.startswith("FFmpeg keyframe extraction failed:")
    assert "failed to map segment from shared object" in message
    assert "libav" in message


@pytest.mark.parametrize(
    ("module", "service_type", "method"),
    [
        ("app.services.scene_detector", SceneDetector, "get_video_duration_ms"),
        ("app.services.keyframe_extractor", KeyframeExtractor, "get_video_dimensions"),
    ],
)
def test_ffprobe_exceeds_memory_limit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    module: str,
    service_type: type,
    method: str,
) -> None:
    _settings(monkeypatch, module)
    with pytest.raises(RuntimeError) as caught:
        getattr(service_type(), method)(_video(tmp_path))
    message = str(caught.value)
    assert message.startswith("ffprobe failed:")
    assert "failed to map segment from shared object" in message
    assert "libav" in message and ".so." in message


def test_worker_memory_limit_records_failure_without_scenes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with real_worker(tmp_path, monkeypatch, ffmpeg_memory_limit_mb=1) as (
        sessions,
        job_id,
        event_id,
    ):
        with pytest.raises(worker.RetryAnalysis) as caught:
            worker._consume(sessions, job_id, event_id)
        assert isinstance(caught.value.__cause__, RuntimeError)
        message = str(caught.value.__cause__)
        assert message.startswith("ffprobe failed:")
        assert "failed to map segment from shared object" in message
        assert "libav" in message and ".so." in message
        with sessions() as db:
            job = db.get(ProcessingJob, job_id)
            assert job is not None
            assert job.status == "retrying"
            assert job.attempt_count == 1
            assert job.current_stage == "failed"
            assert job.error == {"code": "scene_detection_failed"}
            assert job.lease_owner is None and job.lease_until is None
            assert db.scalar(select(func.count(Scene.id))) == 0
