"""ING-004: Unit tests for KeyframeExtractor service."""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from app.services.keyframe_extractor import (
    KeyframeResult,
    create_keyframe_extractor,
)


class TestKeyframeExtractor:
    """Tests for KeyframeExtractor class."""

    def test_extract_keyframe_creates_jpeg(self):
        """Should extract single frame as JPEG at given timestamp."""
        mock_image_data = b"fake_jpeg_data"

        with patch("subprocess.run") as mock_run:
            # First call: ffprobe for dimensions
            # Second call: ffmpeg for extraction
            mock_run.side_effect = [
                Mock(returncode=0, stdout="1920x1080\n", stderr=""),  # ffprobe
                Mock(returncode=0, stdout=mock_image_data, stderr=b""),  # ffmpeg
            ]

            extractor = create_keyframe_extractor()
            result = extractor.extract_keyframe(
                Path("test.mp4"),
                5000,  # 5 seconds
                format="jpeg",
                quality=80,
            )

            assert isinstance(result, KeyframeResult)
            assert result.format == "jpeg"
            assert result.image_bytes == mock_image_data
            assert result.width == 1920
            assert result.height == 1080

    def test_extract_keyframe_creates_png(self):
        """Should extract single frame as PNG at given timestamp."""
        mock_image_data = b"fake_png_data"

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0, stdout="1280x720\n", stderr=""),  # ffprobe
                Mock(returncode=0, stdout=mock_image_data, stderr=b""),  # ffmpeg
            ]

            extractor = create_keyframe_extractor()
            result = extractor.extract_keyframe(
                Path("test.mp4"),
                5000,
                format="png",
                quality=9,
            )

            assert result.format == "png"
            assert result.image_bytes == mock_image_data
            assert result.width == 1280
            assert result.height == 720

    def test_extract_keyframe_at_scene_middle(self):
        """Should extract keyframe at scene midpoint."""
        mock_image_data = b"fake_middle_frame"

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0, stdout="1920x1080\n", stderr=""),
                Mock(returncode=0, stdout=mock_image_data, stderr=b""),
            ]

            extractor = create_keyframe_extractor()
            result = extractor.extract_keyframe_at_scene_middle(
                Path("test.mp4"),
                0,    # start_ms
                10000, # end_ms
                format="jpeg",
                quality=80,
            )

            # Should extract at 5000ms (middle)
            assert result.image_bytes == mock_image_data

    def test_extract_keyframe_at_scene_start(self):
        """Should extract keyframe at scene start."""
        mock_image_data = b"fake_start_frame"

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0, stdout="1920x1080\n", stderr=""),
                Mock(returncode=0, stdout=mock_image_data, stderr=b""),
            ]

            extractor = create_keyframe_extractor()
            result = extractor.extract_keyframe_at_scene_start(
                Path("test.mp4"),
                5000,  # start_ms
                format="jpeg",
                quality=80,
            )

            # Should extract at 5000ms (start)
            assert result.image_bytes == mock_image_data

    def test_extract_keyframe_handles_ffmpeg_failure(self):
        """Should raise exception when FFmpeg fails."""
        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0, stdout="1920x1080\n", stderr=""),  # ffprobe succeeds
                Mock(returncode=1, stdout=b"", stderr=b"ffmpeg error: invalid timestamp"),  # ffmpeg fails
            ]

            extractor = create_keyframe_extractor()
            with pytest.raises(RuntimeError, match="FFmpeg keyframe extraction failed"):
                extractor.extract_keyframe(Path("test.mp4"), 5000)

    def test_extract_keyframe_handles_empty_output(self):
        """Should raise when FFmpeg produces no output."""
        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0, stdout="1920x1080\n", stderr=""),  # ffprobe
                Mock(returncode=0, stdout=b"", stderr=b""),  # ffmpeg empty
            ]

            extractor = create_keyframe_extractor()
            with pytest.raises(RuntimeError, match="FFmpeg produced no output"):
                extractor.extract_keyframe(Path("test.mp4"), 5000)

    def test_get_video_dimensions_parses_correctly(self):
        """Should parse width and height from ffprobe output."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="1920x1080\n",
                stderr="",
            )

            extractor = create_keyframe_extractor()
            width, height = extractor.get_video_dimensions(Path("test.mp4"))

            assert width == 1920
            assert height == 1080

    def test_get_video_dimensions_handles_failure(self):
        """Should raise when ffprobe fails."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                returncode=1,
                stdout="",
                stderr="ffprobe error",
            )

            extractor = create_keyframe_extractor()
            with pytest.raises(RuntimeError, match="ffprobe failed"):
                extractor.get_video_dimensions(Path("test.mp4"))

    def test_get_video_dimensions_handles_invalid_output(self):
        """Should raise when ffprobe output cannot be parsed."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="invalid\n",
                stderr="",
            )

            extractor = create_keyframe_extractor()
            with pytest.raises(RuntimeError, match="Could not parse video dimensions"):
                extractor.get_video_dimensions(Path("test.mp4"))

    def test_invalid_format_raises(self):
        """Should raise ValueError for invalid format."""
        extractor = create_keyframe_extractor()
        with pytest.raises(ValueError, match="format must be 'jpeg' or 'png'"):
            extractor.extract_keyframe(Path("test.mp4"), 5000, format="gif")

    def test_invalid_jpeg_quality_raises(self):
        """Should raise ValueError for JPEG quality out of range."""
        extractor = create_keyframe_extractor()
        with pytest.raises(ValueError, match="JPEG quality must be between 1 and 100"):
            extractor.extract_keyframe(Path("test.mp4"), 5000, format="jpeg", quality=0)
        with pytest.raises(ValueError, match="JPEG quality must be between 1 and 100"):
            extractor.extract_keyframe(Path("test.mp4"), 5000, format="jpeg", quality=101)

    def test_invalid_png_quality_raises(self):
        """PNG accepts the public 1-100 quality range."""
        extractor = create_keyframe_extractor()
        with pytest.raises(ValueError, match="PNG quality must be between 1 and 100"):
            extractor.extract_keyframe(Path("test.mp4"), 5000, format="png", quality=0)
        with pytest.raises(ValueError, match="PNG quality must be between 1 and 100"):
            extractor.extract_keyframe(Path("test.mp4"), 5000, format="png", quality=101)

    def test_jpeg_quality_mapping_via_ffmpeg_call(self):
        """Should pass correct -q:v value to FFmpeg for JPEG quality."""
        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0, stdout="1920x1080\n", stderr=""),
                Mock(returncode=0, stdout=b"jpeg_data", stderr=b""),
            ]

            extractor = create_keyframe_extractor()

            # Quality 80 -> FFmpeg quality = max(1, min(31, int(31 * (100-80)/100))) = max(1, min(31, 6)) = 6
            extractor.extract_keyframe(Path("test.mp4"), 5000, format="jpeg", quality=80)

            # Check the ffmpeg call (second call) has correct -q:v
            ffmpeg_call = mock_run.call_args_list[1]
            cmd = ffmpeg_call[0][0]
            assert "-q:v" in cmd
            q_index = cmd.index("-q:v")
            assert cmd[q_index + 1] == "6"

    def test_png_quality_passed_directly(self):
        """Should pass PNG quality directly to FFmpeg."""
        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0, stdout="1920x1080\n", stderr=""),
                Mock(returncode=0, stdout=b"png_data", stderr=b""),
            ]

            extractor = create_keyframe_extractor()

            extractor.extract_keyframe(Path("test.mp4"), 5000, format="png", quality=80)

            # Check the encoder and API-quality-to-compression mapping.
            ffmpeg_call = mock_run.call_args_list[1]
            cmd = ffmpeg_call[0][0]
            assert cmd[cmd.index("-c:v") + 1] == "png"
            assert "-q:v" in cmd
            q_index = cmd.index("-q:v")
            assert cmd[q_index + 1] == "2"

    def test_extract_keyframe_uses_correct_timestamp(self):
        """Should use correct timestamp in -ss parameter."""
        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0, stdout="1920x1080\n", stderr=""),
                Mock(returncode=0, stdout=b"jpeg_data", stderr=b""),
            ]

            extractor = create_keyframe_extractor()

            extractor.extract_keyframe(Path("test.mp4"), 12345, format="jpeg", quality=80)

            # Check the ffmpeg call has correct -ss (12345ms = 12.345s)
            ffmpeg_call = mock_run.call_args_list[1]
            cmd = ffmpeg_call[0][0]
            assert "-ss" in cmd
            ss_index = cmd.index("-ss")
            assert cmd[ss_index + 1] == "12.345"


class TestKeyframeResult:
    """Tests for KeyframeResult dataclass."""

    def test_keyframe_result_creation(self):
        """KeyframeResult should store all fields."""
        result = KeyframeResult(
            image_bytes=b"test",
            width=1920,
            height=1080,
            format="jpeg",
        )

        assert result.image_bytes == b"test"
        assert result.width == 1920
        assert result.height == 1080
        assert result.format == "jpeg"
