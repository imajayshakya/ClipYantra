"""AC-ING-004-006: fetch generated images, not just metadata or a URL string."""

import secrets
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from app.api.v1.endpoints import scenes as endpoints
from app.db.models import MediaAsset, OutboxEvent, Scene
from app.db.source_repository import SourceRepository
from app.services import scene_detection_job as worker
from app.services.keyframe_extractor import KeyframeExtractor, KeyframeResult
from app.services.scene_detector import SceneBoundary, SceneDetector
from celery import Celery
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session

# Use shared fixtures from conftest
from tests.integration.conftest import PATH


@pytest.mark.parametrize("image_format", ["jpeg", "png"])
def test_download_link_returns_each_generated_image(
    seeded: tuple[Session, TestClient, Celery], monkeypatch: pytest.MonkeyPatch, image_format: str
) -> None:
    cfg = worker.get_settings().model_copy(
        update={"app_env": "test", "keyframe_signing_key": SecretStr(secrets.token_urlsafe(32))}
    )
    monkeypatch.setattr(endpoints, "get_settings", lambda: cfg)
    monkeypatch.setattr(worker, "get_settings", lambda: cfg)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not shutil.which("ffprobe"):
        pytest.skip("native FFmpeg/FFprobe required for keyframe HTTP acceptance")
    source = Path(cfg.storage_local_root) / "input.mp4"
    subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=64x64:rate=3:duration=2",
            "-c:v",
            "mpeg4",
            str(source),
        ],
        check=True,
        timeout=30,
    )
    expected: dict[int, bytes] = {}
    real_extract = KeyframeExtractor.extract_keyframe_at_scene_middle

    def detect(self: SceneDetector, path: Path, **kwargs: object) -> list[SceneBoundary]:
        return [SceneBoundary(0, 1000, 1), SceneBoundary(1000, 2000, 1)]

    def extract(
        self: KeyframeExtractor, path: Path, start: int, end: int, **kwargs: object
    ) -> KeyframeResult:
        frame = real_extract(self, path, start, end, **kwargs)
        assert frame.image_bytes.startswith(
            b"\x89PNG\r\n\x1a\n" if image_format == "png" else b"\xff\xd8"
        )
        expected[start] = frame.image_bytes
        return frame

    monkeypatch.setattr(SceneDetector, "detect_scenes", detect)
    monkeypatch.setattr(KeyframeExtractor, "extract_keyframe_at_scene_middle", extract)

    sessions, client, test_celery = seeded
    response = client.post(
        PATH + "/detect", json={} if image_format == "jpeg" else {"keyframe_format": image_format}
    )
    assert response.status_code == 202
    job = response.json()["job_id"]
    with sessions() as db:
        event_id = db.execute(select(OutboxEvent.event_id)).scalar_one()
    worker.scene_detection_v1.run(job_id=job, event_id=event_id, version=1)
    with sessions() as db:
        rows = list(db.scalars(select(Scene).order_by(Scene.start_ms)))
        assert len(rows) == 2 and all(s.keyframe_asset_id for s in rows)
        assert len({s.keyframe_asset_id for s in rows}) == 2
        assert db.query(MediaAsset).count() == 3
        assert SourceRepository(sessions).get_media_asset_by_source("source").id == "asset"
    listing = client.get(PATH + "/")
    assert listing.status_code == 200
    assert {s["start_ms"] for s in listing.json()["scenes"]} == {0, 1000}
    assert len(listing.json()["scenes"]) == listing.json()["total"] == 2
    for scene in listing.json()["scenes"]:
        detail = client.get(PATH + "/" + scene["scene_id"])
        assert (
            detail.status_code == 200
            and scene["keyframe_asset_id"] == detail.json()["keyframe_asset_id"]
        )
        for link in [scene["keyframe_url"], detail.json()["keyframe_url"]]:
            assert link and urlsplit(link).scheme in {"", "http", "https"}
            fetched = client.get(link)
            assert (
                fetched.status_code == 200
                and fetched.headers["content-type"] == f"image/{image_format}"
            )
            assert fetched.content == expected[scene["start_ms"]]
        # Workspace headers have no authority over the signed resource identity.
        assert client.get(link, headers={"X-Workspace-ID": "other"}).status_code == 200
        unauthenticated = TestClient(client.app)
        assert unauthenticated.get(link).status_code == 401
        assert client.get(link + "x").status_code in {400, 401, 403, 404, 422}
    from app.services import keyframe_links

    expires = int(parse_qs(urlsplit(link).query)["expires"][0])
    with monkeypatch.context() as scoped:
        scoped.setattr(keyframe_links, "time", SimpleNamespace(time=lambda: expires))
        assert client.get(link).status_code == 404
    for update in ({"app_env": "production"}, {"keyframe_signing_key": None}):
        with monkeypatch.context() as scoped:
            restricted = cfg.model_copy(update=update)
            scoped.setattr(endpoints, "get_settings", lambda settings=restricted: settings)
            assert client.get(PATH + "/").status_code in {403, 503}
            assert client.get(link).status_code in {403, 503}
    previous = link
    replacement = client.post(
        PATH + "/" + scene["scene_id"] + "/retry",
        json={"keyframe_format": image_format, "keyframe_quality": 80},
    )
    assert replacement.status_code == 200
    assert replacement.json()["keyframe_asset_id"] != scene["keyframe_asset_id"]
    assert client.get(replacement.json()["keyframe_url"]).content == expected[scene["start_ms"]]
    assert client.get(previous).status_code == 404
    replacement_id = replacement.json()["keyframe_asset_id"]
    assert (
        client.post(f"/api/v1/sources/{replacement_id}/scenes/detect", json={}).status_code == 404
    )
    with sessions() as db:
        missing = db.get_one(MediaAsset, replacement_id)
        (Path(cfg.storage_local_root) / missing.storage_key).unlink()
    remaining = client.get(PATH + "/")
    assert remaining.status_code == 200
    assert remaining.json()["total"] == len(remaining.json()["scenes"]) == 2
    (healthy,) = [s for s in remaining.json()["scenes"] if s["keyframe_url"]]
    assert client.get(healthy["keyframe_url"]).content == expected[healthy["start_ms"]]
    assert client.get(replacement.json()["keyframe_url"]).status_code == 404
