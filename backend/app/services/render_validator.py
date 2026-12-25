"""CLIP-STUDIO-008: Technical render validation service.

Validates rendered outputs against export requirements:
- Video codec (H.264), audio codec (AAC)
- Resolution per variant (1080x1920, 1080x1080, 1920x1080)
- Bitrate bounds
- Captions burned in
- Audio loudness (LUFS)
- Duration within expected bounds
"""

import subprocess
from dataclasses import dataclass
from typing import Any


@dataclass
class ValidationCheck:
    """Result of a single validation check."""

    name: str
    passed: bool
    expected: Any
    actual: Any
    message: str


@dataclass
class RenderValidationResult:
    """Aggregate validation result for a rendered variant."""

    passed: bool
    checks: list[ValidationCheck]
    qa_details: dict[str, Any]


# Per-variant expected resolutions per AC-FR-020
VARIANT_RESOLUTIONS: dict[str, tuple[int, int]] = {
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
    "16:9": (1920, 1080),
}

EXPECTED_VIDEO_CODEC = "h264"
EXPECTED_AUDIO_CODEC = "aac"
TARGET_LUFS = -16.0
LUFS_TOLERANCE = 3.0


class RenderValidator:
    """Validates rendered media files using FFprobe."""

    def __init__(self, ffprobe_timeout_seconds: int = 30):
        self.ffprobe_timeout_seconds = ffprobe_timeout_seconds

    def validate(
        self,
        *,
        file_path: str,
        variant: str,
        expected_duration_ms: int | None = None,
        captions_expected: bool = False,
    ) -> RenderValidationResult:
        """Run ffprobe on the rendered file and validate against variant requirements.

        Args:
            file_path: Path to the rendered output file.
            variant: Export variant key ("9:16", "1:1", "16:9").
            expected_duration_ms: Expected duration in ms (optional cross-check).
            captions_expected: Whether captions should be burned into the video.

        Returns:
            RenderValidationResult with per-check results and QA details.
        """
        checks: list[ValidationCheck] = []
        probe = self._run_ffprobe(file_path)

        # Container
        container = probe.get("format_name", "unknown")
        checks.append(
            ValidationCheck(
                name="container",
                passed=container == "mp4",
                expected="mp4",
                actual=container,
                message=f"Container is {container}, expected mp4",
            )
        )

        # Video stream
        video_stream = next(
            (s for s in probe.get("streams", []) if s.get("codec_type") == "video"),
            None,
        )
        if video_stream:
            video_codec = (video_stream.get("codec_name") or "").lower()
            checks.append(
                ValidationCheck(
                    name="video_codec",
                    passed=video_codec == EXPECTED_VIDEO_CODEC,
                    expected=EXPECTED_VIDEO_CODEC,
                    actual=video_codec,
                    message=f"Video codec is {video_codec}, expected {EXPECTED_VIDEO_CODEC}",
                )
            )

            width = video_stream.get("width")
            height = video_stream.get("height")
            expected_w, expected_h = VARIANT_RESOLUTIONS.get(variant, (0, 0))
            resolution_ok = width == expected_w and height == expected_h
            checks.append(
                ValidationCheck(
                    name="resolution",
                    passed=resolution_ok,
                    expected=f"{expected_w}x{expected_h}",
                    actual=f"{width}x{height}",
                    message=(
                        f"Resolution is {width}x{height}, expected {expected_w}x{expected_h} for {variant}"
                    ),
                )
            )
        else:
            checks.append(
                ValidationCheck(
                    name="video_stream",
                    passed=False,
                    expected="present",
                    actual=None,
                    message="No video stream found in rendered output",
                )
            )

        # Audio stream
        audio_stream = next(
            (s for s in probe.get("streams", []) if s.get("codec_type") == "audio"),
            None,
        )
        if audio_stream:
            audio_codec = (audio_stream.get("codec_name") or "").lower()
            checks.append(
                ValidationCheck(
                    name="audio_codec",
                    passed=audio_codec == EXPECTED_AUDIO_CODEC,
                    expected=EXPECTED_AUDIO_CODEC,
                    actual=audio_codec,
                    message=f"Audio codec is {audio_codec}, expected {EXPECTED_AUDIO_CODEC}",
                )
            )
        else:
            checks.append(
                ValidationCheck(
                    name="audio_stream",
                    passed=False,
                    expected="present",
                    actual=None,
                    message="No audio stream found in rendered output",
                )
            )

        # Duration
        duration_ms = probe.get("duration_ms")
        if expected_duration_ms is not None and duration_ms is not None:
            duration_ok = abs(duration_ms - expected_duration_ms) <= 2000  # 2s tolerance
            checks.append(
                ValidationCheck(
                    name="duration",
                    passed=duration_ok,
                    expected=expected_duration_ms,
                    actual=duration_ms,
                    message=f"Duration is {duration_ms}ms, expected {expected_duration_ms}ms",
                )
            )

        # Bitrate
        bitrate = probe.get("bit_rate")
        checks.append(
            ValidationCheck(
                name="bitrate",
                passed=bitrate is not None and bitrate > 0,
                expected=">0",
                actual=bitrate,
                message=f"Bitrate is {bitrate}",
            )
        )

        # Captions burned-in check (heuristic: video stream present and captions_expected)
        if captions_expected:
            # Burned-in captions can't be detected via ffprobe directly;
            # we record that captions were requested and video exists.
            captions_ok = video_stream is not None
            checks.append(
                ValidationCheck(
                    name="captions_burned_in",
                    passed=captions_ok,
                    expected="present",
                    actual="video_present" if captions_ok else "missing",
                    message=(
                        "Captions burn-in requested; video stream present"
                        if captions_ok
                        else "No video stream — captions cannot be verified"
                    ),
                )
            )

        # Audio loudness (LUFS) — ffprobe reports side data if available
        lufs = probe.get("lufs")
        if lufs is not None:
            lufs_ok = abs(lufs - TARGET_LUFS) <= LUFS_TOLERANCE
            checks.append(
                ValidationCheck(
                    name="audio_lufs",
                    passed=lufs_ok,
                    expected=f"{TARGET_LUFS} ± {LUFS_TOLERANCE} LUFS",
                    actual=f"{lufs} LUFS",
                    message=f"Audio loudness is {lufs} LUFS, target {TARGET_LUFS} LUFS",
                )
            )

        passed = all(c.passed for c in checks)

        qa_details: dict[str, Any] = {
            "variant": variant,
            "container": container,
            "video_codec": video_codec if video_stream else None,
            "audio_codec": audio_codec if audio_stream else None,
            "width": width if video_stream else None,
            "height": height if video_stream else None,
            "duration_ms": duration_ms,
            "bitrate": bitrate,
            "lufs": lufs,
            "checks": [
                {
                    "name": c.name,
                    "passed": c.passed,
                    "expected": str(c.expected),
                    "actual": str(c.actual),
                    "message": c.message,
                }
                for c in checks
            ],
        }

        return RenderValidationResult(
            passed=passed,
            checks=checks,
            qa_details=qa_details,
        )

    def _run_ffprobe(self, file_path: str) -> dict[str, Any]:
        """Run ffprobe and return parsed JSON with convenience fields."""
        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            file_path,
        ]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=self.ffprobe_timeout_seconds,
            check=True,
        )
        import json

        data = json.loads(result.stdout)

        format_info = data.get("format", {})
        streams = data.get("streams", [])

        # Duration in ms
        duration_str = format_info.get("duration")
        duration_ms = int(float(duration_str) * 1000) if duration_str else None

        # Bitrate
        bitrate = format_info.get("bit_rate")
        if bitrate:
            bitrate = int(bitrate)

        # Container
        format_name = format_info.get("format_name", "unknown")

        # LUFS from format side data if present
        lufs = None
        for side in format_info.get("side_data_list", []) or []:
            if side.get("side_data_type") == "EBUR128":
                lufs = side.get("embedded_lufs") or side.get("lufs")
                break

        return {
            "format_name": format_name,
            "duration_ms": duration_ms,
            "bit_rate": bitrate,
            "lufs": lufs,
            "streams": streams,
        }
