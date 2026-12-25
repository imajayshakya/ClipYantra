"""CLIP-STUDIO-008: FFmpeg command builder per render variant.

Builds filter graphs for captions burn-in, crop, B-roll overlay, and effects
across three export variants: 9:16 (1080x1920), 1:1 (1080x1080), 16:9 (1920x1080).
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RenderVariantSpec:
    """Specification for a single export variant."""

    variant: str
    width: int
    height: int
    aspect_ratio: str


# Supported export variants per AC-FR-020
VARIANT_SPECS: dict[str, RenderVariantSpec] = {
    "9:16": RenderVariantSpec("9:16", 1080, 1920, "9:16"),
    "1:1": RenderVariantSpec("1:1", 1080, 1080, "1:1"),
    "16:9": RenderVariantSpec("16:9", 1920, 1080, "16:9"),
}

SUPPORTED_VIDEO_CODEC = "libx264"
SUPPORTED_AUDIO_CODEC = "aac"


class RenderPipelineError(ValueError):
    """Raised when render pipeline cannot build a valid command."""


def build_filter_graph(
    *,
    variant: str,
    timeline: dict[str, Any],
    captions: list[dict[str, Any]] | None = None,
    broll_overlays: list[dict[str, Any]] | None = None,
    effects: list[dict[str, Any]] | None = None,
    crop: dict[str, Any] | None = None,
) -> str:
    """Build an FFmpeg filtergraph string for the given variant and timeline.

    Args:
        variant: Export variant key ("9:16", "1:1", "16:9").
        timeline: Timeline dict with tracks and clips.
        captions: Optional caption entries with text, start, end, style.
        broll_overlays: Optional B-roll overlay entries.
        effects: Optional effect entries.
        crop: Optional crop parameters {top, right, bottom, left} in percent.

    Returns:
        A FFmpeg -filter_compatible string.
    """
    spec = VARIANT_SPECS.get(variant)
    if spec is None:
        raise RenderPipelineError(f"Unknown variant: {variant}")

    filters: list[str] = []
    captions = captions or []
    broll_overlays = broll_overlays or []
    effects = effects or []

    # Base scale to fit within variant dimensions preserving aspect, then pad
    filters.append(
        f"scale={spec.width}:{spec.height}:force_original_aspect_ratio=decrease"
    )
    filters.append(f"pad={spec.width}:{spec.height}:(ow-iw)/2:(oh-ih)/2")

    # Crop if specified (percent values 0-100)
    if crop:
        top = max(0, min(100, int(crop.get("top", 0))))
        right = max(0, min(100, int(crop.get("right", 0))))
        bottom = max(0, min(100, int(crop.get("bottom", 0))))
        left = max(0, min(100, int(crop.get("left", 0))))
        if top or right or bottom or left:
            # Express crop as a box: keep central region after trimming edges
            w_expr = f"iw*(100-{left}-{right})/100"
            h_expr = f"ih*(100-{top}-{bottom})/100"
            x_expr = f"iw*{left}/100"
            y_expr = f"ih*{top}/100"
            filters.append(f"crop={w_expr}:{h_expr}:{x_expr}:{y_expr}")
            # Re-scale after crop to fit variant
            filters.append(
                f"scale={spec.width}:{spec.height}:force_original_aspect_ratio=decrease"
            )
            filters.append(f"pad={spec.width}:{spec.height}:(ow-iw)/2:(oh-ih)/2")

    # Caption burn-in: drawtext per caption segment
    for idx, cap in enumerate(captions):
        text = cap.get("text", "").replace("'", "'\\''")
        start = cap.get("start", 0)
        end = cap.get("end", 0)
        fontsize = cap.get("fontsize", 24)
        fontcolor = cap.get("fontcolor", "white")
        box = 1 if cap.get("box", True) else 0
        boxcolor = cap.get("boxcolor", "black@0.5")
        y = cap.get("y", "h/2")
        enable_expr = f"between(t,{start},{end})"
        filters.append(
            f"drawtext=text='{text}':enable='{enable_expr}':"
            f"fontsize={fontsize}:fontcolor={fontcolor}:"
            f"x=(w-text_w)/2:y={y}:box={box}:boxcolor={boxcolor}"
        )

    # B-roll overlays
    for idx, ov in enumerate(broll_overlays):
        start = ov.get("start", 0)
        end = ov.get("end", 0)
        opacity = ov.get("opacity", 1.0)
        enable_expr = f"between(t,{start},{end})"
        filters.append(
            f"movie={ov.get('asset_path','')}[ov{idx}];"
            f"[ov{idx}]scale={spec.width}:{spec.height}[scaled{idx}];"
            f"[scaled{idx}]format=rgba,colorchannelmixer=aa={opacity}[faded{idx}];"
            f"[main][faded{idx}]overlay=enable='{enable_expr}'[main{idx}]"
        )

    # Effects chain placeholder (color, blur, etc.)
    for idx, eff in enumerate(effects):
        eff_type = eff.get("type", "none")
        if eff_type == "blur":
            amount = eff.get("amount", 5)
            filters.append(f"boxblur={amount}:{amount}")
        elif eff_type == "brightness":
            level = eff.get("level", 1.0)
            filters.append(f"eq=brightness={level}")
        elif eff_type == "contrast":
            level = eff.get("level", 1.0)
            filters.append(f"eq=contrast={level}")

    return ",".join(filters)


def build_ffmpeg_command(
    *,
    input_path: str,
    output_path: str,
    variant: str,
    filter_graph: str | None = None,
    captions_burn_in: bool = True,
    audio_normalize: bool = True,
    crf: int = 23,
    preset: str = "medium",
    extra_inputs: list[str] | None = None,
) -> list[str]:
    """Build a FFmpeg command argument list (no shell interpolation).

    Args:
        input_path: Path to the source media file.
        output_path: Path for the rendered output file.
        variant: Export variant key ("9:16", "1:1", "16:9").
        filter_graph: Optional pre-built filter_complex string.
        captions_burn_in: Whether captions are burned into video.
        audio_normalize: Whether to apply loudnorm audio normalization.
        crf: x264 constant rate factor (quality).
        preset: x264 encoding preset.
        extra_inputs: Additional input file paths (e.g. B-roll assets).

    Returns:
        A list of command arguments safe for subprocess execution.
    """
    spec = VARIANT_SPECS.get(variant)
    if spec is None:
        raise RenderPipelineError(f"Unknown variant: {variant}")

    cmd: list[str] = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]

    # Main input
    cmd.extend(["-i", input_path])

    # Extra inputs (B-roll assets, etc.)
    for _ in extra_inputs or []:
        cmd.extend(["-i", _])

    # Video filter
    vf = filter_graph or (
        f"scale={spec.width}:{spec.height}:force_original_aspect_ratio=decrease,"
        f"pad={spec.width}:{spec.height}:(ow-iw)/2:(oh-ih)/2"
    )
    cmd.extend(["-vf", vf])

    # Video codec and quality
    cmd.extend(["-c:v", SUPPORTED_VIDEO_CODEC, "-crf", str(crf), "-preset", preset])

    # Audio
    cmd.extend(["-c:a", SUPPORTED_AUDIO_CODEC, "-b:a", "128k"])
    if audio_normalize:
        cmd.extend(["-af", "loudnorm=I=-16:TP=-1.5:LRA=11"])

    # Output
    cmd.append(output_path)
    return cmd


def variant_output_path(output_dir: str, draft_id: str, version: int, variant: str) -> str:
    """Compute the output file path for a render variant."""
    return f"{output_dir}/{draft_id}_v{version}_{variant}.mp4"
