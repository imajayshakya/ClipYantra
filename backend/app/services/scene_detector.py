"""ING-004: Scene detection service using FFmpeg."""

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings
from app.services.subprocess_limits import get_ffmpeg_preexec_fn


@dataclass(frozen=True)
class SceneBoundary:
    """Represents a detected scene boundary."""
    start_ms: int
    end_ms: int
    score: float


class SceneDetector:
    """FFmpeg-based scene detection using the 'select' filter."""

    def __init__(
        self, ffmpeg_path: str | None = None, ffprobe_path: str | None = None
    ) -> None:
        settings = get_settings()
        self.ffmpeg_path = ffmpeg_path or settings.ffmpeg_path
        self.ffprobe_path = ffprobe_path or settings.ffprobe_path
        self.default_threshold = settings.scene_default_threshold
        self.min_duration_ms = settings.scene_min_duration_ms
        self.probe_timeout = settings.ffmpeg_probe_timeout_seconds
        self.detection_timeout = settings.ffmpeg_detection_timeout_seconds
        self._preexec = get_ffmpeg_preexec_fn(settings.ffmpeg_memory_limit_mb)

    def get_video_duration_ms(self, video_path: Path) -> int:
        """Get video duration in milliseconds using ffprobe."""
        cmd = [
            self.ffprobe_path,
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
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
        duration_sec = float(result.stdout.strip())
        return int(duration_sec * 1000)

    def detect_scenes(
        self,
        video_path: Path,
        threshold: float | None = None,
        min_duration_ms: int | None = None,
    ) -> list[SceneBoundary]:
        """
        Detect scene boundaries in a video.

        Uses FFmpeg's 'select' filter with scene detection:
        select='gt(scene,<threshold>)',showinfo

        Args:
            video_path: Path to the video file
            threshold: Scene change threshold (0.1-1.0), lower = more sensitive
            min_duration_ms: Minimum scene duration in milliseconds

        Returns:
            List of SceneBoundary objects with start_ms, end_ms, and score
        """
        if threshold is None:
            threshold = self.default_threshold
        if min_duration_ms is None:
            min_duration_ms = self.min_duration_ms

        # Validate parameters
        if not 0.1 <= threshold <= 1.0:
            raise ValueError("threshold must be between 0.1 and 1.0")
        if min_duration_ms < 500:
            raise ValueError("min_duration_ms must be at least 500")

        video_duration_ms = self.get_video_duration_ms(video_path)

        # FFmpeg command to detect scenes
        # select='gt(scene,0.3)' - detect scene changes above threshold
        # showinfo - output frame info including timestamps
        # -f null - discard output video
        cmd = [
            self.ffmpeg_path,
            "-hide_banner",
            "-loglevel", "info",
            "-i", str(video_path),
            "-vf", f"select='gt(scene,{threshold})',showinfo",
            "-f", "null",
            "-",
        ]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=self.detection_timeout,
            preexec_fn=self._preexec,
        )

        if result.returncode != 0 and result.stderr and "showinfo" not in result.stderr:
            raise RuntimeError(f"FFmpeg scene detection failed: {result.stderr}")

        # Parse pts_time values from FFmpeg showinfo diagnostics on stderr.
        scene_times = []
        for line in result.stderr.split('\n'):
            if "showinfo" in line and "pts_time:" in line:
                # Extract pts_time
                match = re.search(r'pts_time:([\d.]+)', line)
                if match:
                    pts_time = float(match.group(1))
                    scene_times.append(int(pts_time * 1000))

        # Build scene boundaries
        # Scene changes are detected at frame boundaries, so scenes are between changes
        boundaries = []

        if not scene_times:
            # No scene changes detected - single scene for entire video
            boundaries.append(SceneBoundary(
                start_ms=0,
                end_ms=video_duration_ms,
                score=1.0,
            ))
        else:
            # First scene starts at 0
            prev_time = 0

            for change_time in scene_times:
                # Ensure minimum duration
                if change_time - prev_time >= min_duration_ms:
                    # Score based on how much the scene change exceeds threshold
                    # This is a simplified scoring - in practice you'd parse the actual scene score
                    boundaries.append(SceneBoundary(
                        start_ms=prev_time,
                        end_ms=change_time,
                        score=threshold,  # placeholder
                    ))
                    prev_time = change_time

            # Last scene goes to end of video
            if video_duration_ms - prev_time >= min_duration_ms:
                boundaries.append(SceneBoundary(
                    start_ms=prev_time,
                    end_ms=video_duration_ms,
                    score=threshold,
                ))

        # Filter out scenes shorter than min_duration
        filtered = [b for b in boundaries if b.end_ms - b.start_ms >= min_duration_ms]

        return filtered


def create_scene_detector() -> SceneDetector:
    """Factory function to create a SceneDetector with settings."""
    return SceneDetector()
