"""ING-004: Unit tests for SceneDetector service."""

from unittest.mock import Mock, patch

import pytest

from app.services.scene_detector import (
    SceneBoundary,
    create_scene_detector,
)


class TestSceneDetector:
    """Tests for SceneDetector class."""

    def test_detect_scenes_parses_pts_time_correctly(self):
        """Scene detection should parse pts_time from FFmpeg stderr."""
        mock_output = (
            "Parsed_showinfo_1 @ 0x... pts_time:0.000000\n"
            "Parsed_showinfo_1 @ 0x... pts_time:5.234000\n"
            "Parsed_showinfo_1 @ 0x... pts_time:12.567000\n"
            "Parsed_showinfo_1 @ 0x... pts_time:25.890000\n"
        )

        with patch("subprocess.run") as mock_run:
            # First call is get_video_duration_ms (ffprobe), second is detect_scenes (ffmpeg)
            mock_run.side_effect = [
                Mock(returncode=0, stdout="30.0\n", stderr=""),  # ffprobe for duration
                Mock(returncode=0, stdout="", stderr=mock_output),  # ffmpeg for scene detection
            ]

            detector = create_scene_detector()
            boundaries = detector.detect_scenes("test.mp4", threshold=0.3, min_duration_ms=1000)

            # 4 scenes: 0-5234, 5234-12567, 12567-25890, 25890-30000
            assert len(boundaries) == 4
            assert boundaries[0].start_ms == 0
            assert boundaries[0].end_ms == 5234
            assert boundaries[1].start_ms == 5234
            assert boundaries[1].end_ms == 12567
            assert boundaries[2].start_ms == 12567
            assert boundaries[2].end_ms == 25890
            assert boundaries[3].start_ms == 25890
            assert boundaries[3].end_ms == 30000

    def test_detect_scenes_filters_by_min_duration(self):
        """Scenes shorter than min_duration_ms should be filtered out (merged into adjacent)."""
        mock_output = (
            "Parsed_showinfo_1 @ 0x... pts_time:0.000000\n"
            "Parsed_showinfo_1 @ 0x... pts_time:0.300000\n"  # 300ms - too short
            "Parsed_showinfo_1 @ 0x... pts_time:5.000000\n"
        )

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0, stdout="10.0\n", stderr=""),  # ffprobe for duration
                Mock(returncode=0, stdout="", stderr=mock_output),  # ffmpeg for scene detection
            ]

            detector = create_scene_detector()
            boundaries = detector.detect_scenes("test.mp4", threshold=0.3, min_duration_ms=1000)

            # Short scene 0-300 filtered, merged with next: 0-5000, 5000-10000
            assert len(boundaries) == 2
            assert boundaries[0].start_ms == 0
            assert boundaries[0].end_ms == 5000
            assert boundaries[1].start_ms == 5000
            assert boundaries[1].end_ms == 10000

    def test_detect_scenes_handles_ffmpeg_failure(self):
        """Should raise exception when FFmpeg fails."""
        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0, stdout="30.0\n", stderr=""),  # ffprobe for duration
                Mock(returncode=1, stdout="", stderr="ffmpeg error: invalid input"),  # ffmpeg fails
            ]

            detector = create_scene_detector()
            with pytest.raises(RuntimeError, match="FFmpeg scene detection failed"):
                detector.detect_scenes("test.mp4")

    def test_detect_scenes_handles_timeout(self):
        """Should raise timeout error for long-running detection."""
        import subprocess
        with patch("subprocess.run") as mock_run:
            # ffprobe succeeds, but ffmpeg times out
            mock_run.side_effect = [
                Mock(returncode=0, stdout="30.0\n", stderr=""),  # ffprobe for duration
                subprocess.TimeoutExpired("ffmpeg", 300),  # ffmpeg times out
            ]

            detector = create_scene_detector()
            with pytest.raises(subprocess.TimeoutExpired):
                detector.detect_scenes("test.mp4")

    def test_get_video_duration_ms_parses_duration(self):
        """Should parse duration from ffprobe output."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="125.567\n",
                stderr="",
            )

            detector = create_scene_detector()
            duration = detector.get_video_duration_ms("test.mp4")
            assert duration == 125567

    def test_get_video_duration_ms_handles_failure(self):
        """Should raise when ffprobe fails."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                returncode=1,
                stdout="",
                stderr="ffprobe error",
            )

            detector = create_scene_detector()
            with pytest.raises(RuntimeError, match="ffprobe failed"):
                detector.get_video_duration_ms("test.mp4")

    def test_detect_scenes_single_scene(self):
        """Should handle video with no scene changes (single scene)."""
        mock_output = ""

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0, stdout="60.0\n", stderr=""),  # ffprobe for duration
                Mock(returncode=0, stdout="", stderr=mock_output),  # ffmpeg for scene detection
            ]

            detector = create_scene_detector()
            boundaries = detector.detect_scenes("test.mp4", threshold=0.3, min_duration_ms=1000)

            assert len(boundaries) == 1
            assert boundaries[0].start_ms == 0
            assert boundaries[0].end_ms == 60000


class TestSceneBoundary:
    """Tests for SceneBoundary dataclass."""

    def test_scene_boundary_creation(self):
        """SceneBoundary should store start_ms, end_ms, and score."""
        boundary = SceneBoundary(start_ms=0, end_ms=5000, score=0.45)
        assert boundary.start_ms == 0
        assert boundary.end_ms == 5000
        assert boundary.score == 0.45

    def test_scene_boundary_duration_property(self):
        """SceneBoundary should compute duration correctly."""
        boundary = SceneBoundary(start_ms=1000, end_ms=6000, score=0.5)
        assert boundary.end_ms - boundary.start_ms == 5000
