"""Unit tests for CLIP-STUDIO-008 render pipeline."""

import pytest

from app.services.render_pipeline import (
    RenderPipelineError,
    build_filter_graph,
    build_ffmpeg_command,
    variant_output_path,
    VARIANT_SPECS,
)


class TestVariantSpecs:
    def test_all_variants_defined(self):
        assert "9:16" in VARIANT_SPECS
        assert "1:1" in VARIANT_SPECS
        assert "16:9" in VARIANT_SPECS

    def test_variant_resolutions(self):
        assert VARIANT_SPECS["9:16"].width == 1080
        assert VARIANT_SPECS["9:16"].height == 1920
        assert VARIANT_SPECS["1:1"].width == 1080
        assert VARIANT_SPECS["1:1"].height == 1080
        assert VARIANT_SPECS["16:9"].width == 1920
        assert VARIANT_SPECS["16:9"].height == 1080


class TestBuildFilterGraph:
    def test_base_filter_graph_no_captions(self):
        graph = build_filter_graph(
            variant="9:16",
            timeline={"tracks": []},
        )
        assert "scale=1080:1920:force_original_aspect_ratio=decrease" in graph
        assert "pad=1080:1920:(ow-iw)/2:(oh-ih)/2" in graph

    def test_unknown_variant_raises(self):
        with pytest.raises(RenderPipelineError):
            build_filter_graph(variant="invalid", timeline={})

    def test_captions_burn_in(self):
        graph = build_filter_graph(
            variant="16:9",
            timeline={"tracks": []},
            captions=[
                {"text": "Hello world", "start": 0, "end": 5, "fontsize": 24},
            ],
        )
        assert "drawtext" in graph
        assert "Hello world" in graph
        assert "between(t,0,5)" in graph

    def test_crop_filter(self):
        graph = build_filter_graph(
            variant="1:1",
            timeline={"tracks": []},
            crop={"top": 10, "right": 10, "bottom": 10, "left": 10},
        )
        assert "crop=" in graph

    def test_blur_effect(self):
        graph = build_filter_graph(
            variant="9:16",
            timeline={"tracks": []},
            effects=[{"type": "blur", "amount": 8}],
        )
        assert "boxblur=8:8" in graph

    def test_brightness_effect(self):
        graph = build_filter_graph(
            variant="9:16",
            timeline={"tracks": []},
            effects=[{"type": "brightness", "level": 1.2}],
        )
        assert "eq=brightness=1.2" in graph


class TestBuildFFmpegCommand:
    def test_command_structure(self):
        cmd = build_ffmpeg_command(
            input_path="/input.mp4",
            output_path="/output.mp4",
            variant="9:16",
        )
        assert cmd[0] == "ffmpeg"
        assert "-y" in cmd
        assert "-hide_banner" in cmd
        assert "-i" in cmd
        assert "/input.mp4" in cmd
        assert "/output.mp4" in cmd
        assert "-c:v" in cmd
        assert "libx264" in cmd
        assert "-c:a" in cmd
        assert "aac" in cmd

    def test_command_no_shell_interpolation(self):
        # Command is a list, safe from shell injection
        cmd = build_ffmpeg_command(
            input_path="/tmp/; rm -rf /;.mp4",
            output_path="/output.mp4",
            variant="1:1",
        )
        assert cmd[0] == "ffmpeg"
        assert "/tmp/; rm -rf /;.mp4" in cmd

    def test_audio_normalize_disabled(self):
        cmd = build_ffmpeg_command(
            input_path="/input.mp4",
            output_path="/output.mp4",
            variant="16:9",
            audio_normalize=False,
        )
        assert "-af" not in cmd

    def test_with_filter_graph(self):
        cmd = build_ffmpeg_command(
            input_path="/input.mp4",
            output_path="/output.mp4",
            variant="9:16",
            filter_graph="scale=1080:1920,pad=1080:1920",
        )
        assert "-vf" in cmd
        assert "scale=1080:1920,pad=1080:1920" in cmd


class TestVariantOutputPath:
    def test_output_path_format(self):
        path = variant_output_path("/renders", "draft-123", 1, "9:16")
        assert path == "/renders/draft-123_v1_9:16.mp4"

    def test_all_variants(self):
        for variant in ("9:16", "1:1", "16:9"):
            path = variant_output_path("/out", "draft-1", 2, variant)
            assert variant in path
            assert path.endswith(".mp4")
