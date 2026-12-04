"""ING-004: Keyframe extraction service using FFmpeg."""

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from app.core.config import get_settings
from app.services.subprocess_limits import get_ffmpeg_preexec_fn


@dataclass(frozen=True)
class KeyframeResult:
    """Result of keyframe extraction."""
    image_bytes: bytes
    format: str
    width: int
    height: int


class KeyframeExtractor:
    """FFmpeg-based keyframe extraction at specific timestamps."""

    def __init__(
        self,
        ffmpeg_path: str | None = None,
        ffprobe_path: str | None = None,
    ) -> None:
        settings = get_settings()
        self.ffmpeg_path = ffmpeg_path or settings.ffmpeg_path
        self.ffprobe_path = ffprobe_path or settings.ffprobe_path
        self.default_format = settings.keyframe_default_format
        self.default_quality = settings.keyframe_default_quality
        self.probe_timeout = settings.ffmpeg_probe_timeout_seconds
        self.keyframe_timeout = settings.ffmpeg_keyframe_timeout_seconds
        self._preexec = get_ffmpeg_preexec_fn(settings.ffmpeg_memory_limit_mb)

    def get_video_dimensions(self, video_path: Path) -> tuple[int, int]:
        """Get video width and height using ffprobe."""
        cmd = [
            self.ffprobe_path,
            "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-of", "csv=s=x:p=0",
            str(video_path),
        ]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=self.probe_timeout,
            preexec_fn=self._preexec,
        )
        if result.returncode != 0:
            raise RuntimeError(f"ffprobe failed: {result.stderr}")
        try:
            width, height = map(int, result.stdout.strip().split('x'))
            return width, height
        except ValueError as exc:
            raise RuntimeError(f"Could not parse video dimensions: {result.stdout}") from exc

    def extract_keyframe(
        self,
        video_path: Path,
        timestamp_ms: int,
        format: Literal["jpeg", "png"] | None = None,
        quality: int | None = None,
    ) -> KeyframeResult:
        """
        Extract a keyframe at the specified timestamp.

        Uses FFmpeg with:
        -ss <timestamp> - seek to timestamp (accurate seeking)
        -vframes 1 - extract only 1 frame
        -f image2pipe - stream encoded image bytes
        -q:v <quality> - JPEG quality or PNG compression (lower = higher quality)

        Args:
            video_path: Path to the video file
            timestamp_ms: Timestamp in milliseconds
            format: Image format ('jpeg' or 'png')
            quality: Quality parameter (1-100 for JPEG or PNG)

        Returns:
            KeyframeResult with image bytes and metadata
        """
        resolved_format: Literal["jpeg", "png"]
        if format is None:
            resolved_format = cast(Literal["jpeg", "png"], self.default_format)
        else:
            resolved_format = format
        if quality is None:
            quality = self.default_quality

        if resolved_format not in ("jpeg", "png"):
            raise ValueError("format must be 'jpeg' or 'png'")

        if resolved_format == "jpeg":
            if not 1 <= quality <= 100:
                raise ValueError("JPEG quality must be between 1 and 100")
            # Convert 1-100 scale to 1-31 for FFmpeg (lower = better in FFmpeg)
            ffmpeg_quality = max(1, min(31, int(31 * (100 - quality) / 100)))
        else:  # png
            if not 1 <= quality <= 100:
                raise ValueError("PNG quality must be between 1 and 100")
            ffmpeg_quality = min(9, max(0, round((100 - quality) * 9 / 99)))

        # Convert ms to seconds for -ss
        timestamp_sec = timestamp_ms / 1000.0

        # Get video dimensions for metadata
        width, height = self.get_video_dimensions(video_path)

        # FFmpeg command for frame extraction
        # -ss before -i for fast (but less accurate) seeking, or after for accurate
        # Using -ss before -i for speed, then -ss after for accuracy
        cmd = [
            self.ffmpeg_path,
            "-hide_banner",
            "-loglevel", "error",
            "-ss", str(timestamp_sec),
            "-i", str(video_path),
            "-vframes", "1",
            "-f", "image2pipe",
            "-c:v", "png" if resolved_format == "png" else "mjpeg",
            "-q:v", str(ffmpeg_quality),
            "-",
        ]

        if resolved_format == "png":
            cmd.extend(["-pix_fmt", "rgb24"])

        result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=self.keyframe_timeout,
            preexec_fn=self._preexec,
        )

        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg keyframe extraction failed: {result.stderr.decode()}")

        if not result.stdout:
            raise RuntimeError("FFmpeg produced no output")

        return KeyframeResult(
            image_bytes=result.stdout,
            format=resolved_format,
            width=width,
            height=height,
        )

    def extract_keyframe_at_scene_middle(
        self,
        video_path: Path,
        scene_start_ms: int,
        scene_end_ms: int,
        format: Literal["jpeg", "png"] | None = None,
        quality: int | None = None,
    ) -> KeyframeResult:
        """
        Extract keyframe at the middle of a scene.

        Args:
            video_path: Path to the video file
            scene_start_ms: Scene start timestamp in milliseconds
            scene_end_ms: Scene end timestamp in milliseconds
            format: Image format ('jpeg' or 'png')
            quality: Quality parameter

        Returns:
            KeyframeResult with image bytes and metadata
        """
        middle_ms = scene_start_ms + (scene_end_ms - scene_start_ms) // 2
        return self.extract_keyframe(video_path, middle_ms, format, quality)

    def extract_keyframe_at_scene_start(
        self,
        video_path: Path,
        scene_start_ms: int,
        format: Literal["jpeg", "png"] | None = None,
        quality: int | None = None,
    ) -> KeyframeResult:
        """
        Extract keyframe at the start of a scene.

        Args:
            video_path: Path to the video file
            scene_start_ms: Scene start timestamp in milliseconds
            format: Image format ('jpeg' or 'png')
            quality: Quality parameter

        Returns:
            KeyframeResult with image bytes and metadata
        """
        return self.extract_keyframe(video_path, scene_start_ms, format, quality)


def create_keyframe_extractor() -> KeyframeExtractor:
    """Factory function to create a KeyframeExtractor with settings."""
    return KeyframeExtractor()
