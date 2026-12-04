"""Short-lived local keyframe links. Storage keys never travel in the URL."""

import hmac
import json
import re
import stat
import time
from pathlib import Path
from urllib.parse import quote, urlencode

from fastapi import HTTPException

from app.core.config import Settings
from app.db.models import MediaAsset, Scene
from app.services.storage_adapter import LocalFilesystemAdapter, StorageAdapter


def local_signing_key(settings: Settings) -> bytes:
    # X-Workspace-ID is a development identity, not authentication.
    if settings.app_env not in {"development", "dev", "test", "testing"}:
        raise HTTPException(403, "Local keyframe downloads are disabled")
    secret = settings.keyframe_signing_key
    key = secret.get_secret_value().encode() if secret else b""
    if len(key.strip()) < 32 or len(set(key)) < 8 or key == settings.secret_key.encode():
        raise HTTPException(503, "Local keyframe signing is unavailable")
    return key


def _signature(key: bytes, workspace: str, media: str, scene: str, frame: str, expires: int) -> str:
    payload = json.dumps(
        ["keyframe-get-v1", workspace, media, scene, frame, expires], separators=(",", ":")
    )
    return hmac.digest(key, payload.encode(), "sha256").hex()


def verify_signature(
    settings: Settings, workspace: str, media: str, scene: str, frame: str, expires: int, sig: str
) -> None:
    key = local_signing_key(settings)
    if (
        expires <= int(time.time())
        or not re.fullmatch(r"[0-9a-f]{64}", sig)
        or not hmac.compare_digest(sig, _signature(key, workspace, media, scene, frame, expires))
    ):
        raise HTTPException(404, "Keyframe not found")


def local_frame_path(
    storage: LocalFilesystemAdapter, media: MediaAsset, scene: Scene, frame: MediaAsset
) -> Path | None:
    """Return None only when the validated local frame is absent."""
    ext = {"png": "png", "jpeg": "jpg"}.get(frame.container)
    if (
        media.asset_role != "original"
        or frame.asset_role != "keyframe"
        or frame.id == media.id
        or scene.media_asset_id != media.id
        or scene.keyframe_asset_id != frame.id
        or frame.workspace_id != media.workspace_id
        or frame.source_id != media.source_id
        or ext is None
        or frame.storage_key == media.storage_key
        or not all(
            re.fullmatch(r"[A-Za-z0-9_-]+", part)
            for part in (media.workspace_id, media.source_id, frame.id)
        )
    ):
        raise HTTPException(404, "Keyframe not found")
    expected = f"workspaces/{media.workspace_id}/sources/{media.source_id}/frames/{frame.id}.{ext}"
    if frame.storage_key != expected:
        raise HTTPException(404, "Keyframe not found")
    try:
        path = Path(storage.get_file_path(expected))
        if path == storage.root / expected and stat.S_ISREG(path.stat().st_mode):
            return path
    except FileNotFoundError:
        return None
    except (OSError, RuntimeError, ValueError):
        pass
    raise HTTPException(404, "Keyframe not found")


def keyframe_url(
    settings: Settings, storage: StorageAdapter, media: MediaAsset, scene: Scene, frame: MediaAsset
) -> str | None:
    if not isinstance(storage, LocalFilesystemAdapter):
        return storage.get_presigned_download_url(frame.storage_key)
    key = local_signing_key(settings)
    if local_frame_path(storage, media, scene, frame) is None:
        return None
    expires = int(time.time()) + settings.keyframe_url_ttl_seconds
    sig = _signature(key, media.workspace_id, media.id, scene.id, frame.id, expires)
    prefix = ("/" + settings.api_v1_str.strip("/")).rstrip("/")
    return (
        f"{prefix}/sources/{quote(media.id, safe='')}/scenes/{quote(scene.id, safe='')}/keyframes/"
        f"{quote(frame.id, safe='')}?{urlencode({'expires': expires, 'sig': sig})}"
    )
