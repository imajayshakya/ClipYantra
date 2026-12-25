"""Unit tests for CLIP-STUDIO-008 render validator."""

import pytest

from app.services.render_validator import (
    RenderValidator,
    VARIANT_RESOLUTIONS,
    EXPECTED_VIDEO_CODEC,
    EXPECTED_AUDIO_CODEC,
)


def make_probe_data(
    format_name="mp4",
    duration="10.0",
    bit_rate="5000000",
    video_codec="h264",
    width=1080,
    height=1920,
    audio_codec="aac",
    lufs=None,
    has_video=True,
    has_audio=True,
):
    streams = []
    if has_video:
        streams.append(
            {
                "codec_type": "video",
                "codec_name": video_codec,
                "width": width,
                "height": height,
            }
        )
    if has_audio:
        streams.append(
            {
                "codec_type": "audio",
                "codec_name": audio_codec,
            }
        )
    side_data = []
    if lufs is not None:
        side_data.append({"side_data_type": "EBUR128", "lufs": lufs})
    return {
        "format_name": format_name,
        "duration": duration,
        "bit_rate": int(bit_rate),
        "lufs": lufs,
        "streams": streams,
        "format": {
            "format_name": format_name,
            "duration": duration,
            "bit_rate": int(bit_rate),
            "side_data_list": side_data,
        },
    }


class TestVariantResolutions:
    def test_all_variants_have_resolutions(self):
        for variant in ("9:16", "1:1", "16:9"):
            assert variant in VARIANT_RESOLUTIONS

    def test_9x16_resolution(self):
        w, h = VARIANT_RESOLUTIONS["9:16"]
        assert (w, h) == (1080, 1920)

    def test_1x1_resolution(self):
        w, h = VARIANT_RESOLUTIONS["1:1"]
        assert (w, h) == (1080, 1080)

    def test_16x9_resolution(self):
        w, h = VARIANT_RESOLUTIONS["16:9"]
        assert (w, h) == (1920, 1080)


class TestRenderValidator:
    def test_validator_creation(self):
        v = RenderValidator()
        assert v is not None

    def test_validate_9x16_passing(self, monkeypatch):
        v = RenderValidator()
        monkeypatch.setattr(
            v, "_run_ffprobe", lambda fp: make_probe_data(height=1920, width=1080)
        )
        result = v.validate(file_path="/fake/out.mp4", variant="9:16")
        assert result.passed is True
        assert result.qa_details["variant"] == "9:16"

    def test_validate_wrong_resolution_fails(self, monkeypatch):
        v = RenderValidator()
        monkeypatch.setattr(
            v, "_run_ffprobe", lambda fp: make_probe_data(width=1920, height=1080)
        )
        result = v.validate(file_path="/fake/out.mp4", variant="9:16")
        assert result.passed is False

    def test_validate_wrong_video_codec_fails(self, monkeypatch):
        v = RenderValidator()
        monkeypatch.setattr(
            v, "_run_ffprobe", lambda fp: make_probe_data(video_codec="hevc")
        )
        result = v.validate(file_path="/fake/out.mp4", variant="9:16")
        assert result.passed is False

    def test_validate_wrong_audio_codec_fails(self, monkeypatch):
        v = RenderValidator()
        monkeypatch.setattr(
            v, "_run_ffprobe", lambda fp: make_probe_data(audio_codec="mp3")
        )
        result = v.validate(file_path="/fake/out.mp4", variant="16:9")
        assert result.passed is False

    def test_validate_container_not_mp4_fails(self, monkeypatch):
        v = RenderValidator()
        monkeypatch.setattr(
            v, "_run_ffprobe", lambda fp: make_probe_data(format_name="mkv")
        )
        result = v.validate(file_path="/fake/out.mp4", variant="9:16")
        assert result.passed is False

    def test_validate_unknown_variant_graceful(self, monkeypatch):
        v = RenderValidator()
        monkeypatch.setattr(
            v, "_run_ffprobe", lambda fp: make_probe_data(width=0, height=0)
        )
        result = v.validate(file_path="/fake/out.mp4", variant="invalid")
        assert "invalid" == result.qa_details["variant"]

    def test_validate_lufs_within_tolerance_passes(self, monkeypatch):
        v = RenderValidator()
        monkeypatch.setattr(
            v,
            "_run_ffprobe",
            lambda fp: make_probe_data(lufs=-16.0, width=1080, height=1080),
        )
        result = v.validate(file_path="/fake/out.mp4", variant="1:1")
        assert result.passed is True

    def test_validate_lufs_outside_tolerance_fails(self, monkeypatch):
        v = RenderValidator()
        monkeypatch.setattr(
            v,
            "_run_ffprobe",
            lambda fp: make_probe_data(lufs=-30.0, width=1920, height=1080),
        )
        result = v.validate(file_path="/fake/out.mp4", variant="16:9")
        assert result.passed is False

    def test_qa_details_structure(self, monkeypatch):
        v = RenderValidator()
        monkeypatch.setattr(
            v, "_run_ffprobe", lambda fp: make_probe_data(height=1080, width=1080)
        )
        result = v.validate(file_path="/fake/out.mp4", variant="1:1")
        assert "variant" in result.qa_details
        assert "checks" in result.qa_details
        assert result.qa_details["variant"] == "1:1"
        assert len(result.checks) > 0
        for check in result.checks:
            assert hasattr(check, "name")
            assert hasattr(check, "passed")
            assert hasattr(check, "message")

    def test_captions_expected_requires_video(self, monkeypatch):
        v = RenderValidator()
        monkeypatch.setattr(
            v, "_run_ffprobe", lambda fp: make_probe_data(has_video=False)
        )
        result = v.validate(
            file_path="/fake/out.mp4", variant="9:16", captions_expected=True
        )
        assert result.passed is False
