"""CLIP-004: deterministic edit operation helpers."""

from copy import deepcopy
from typing import Any


class EditOperationError(ValueError):
    """Raised when an edit operation violates timeline boundaries or constraints."""


def trim_clip(
    clip: dict[str, Any],
    *,
    start_time: int | None = None,
    end_time: int | None = None,
) -> dict[str, Any]:
    result = deepcopy(clip)
    old_start = int(result["start_time"])
    old_end = int(result["end_time"])
    new_start = old_start if start_time is None else int(start_time)
    new_end = old_end if end_time is None else int(end_time)

    if new_start < 0 or new_end <= new_start or new_end - new_start < 1000:
        raise EditOperationError("Trim bounds must keep at least 1000 ms of clip duration")

    source_start = result.get("source_start")
    source_end = result.get("source_end")
    if source_start is not None:
        old_duration = old_end - old_start
        source_duration = int(source_end) - int(source_start) if source_end is not None else old_duration
        scale = source_duration / old_duration
        result["source_start"] = int(source_start) + round((new_start - old_start) * scale)
    if source_end is not None:
        old_duration = old_end - old_start
        source_duration = int(source_end) - int(source_start) if source_start is not None else old_duration
        scale = source_duration / old_duration
        result["source_end"] = int(source_end) - round((old_end - new_end) * scale)
    if int(result.get("source_start", 0)) > int(result.get("source_end", 0)):
        raise EditOperationError("Trim bounds exceed the source duration")

    result["start_time"] = new_start
    result["end_time"] = new_end
    return result


def split_clip(clip: dict[str, Any], *, split_time: int) -> tuple[dict[str, Any], dict[str, Any]]:
    start_time = int(clip["start_time"])
    end_time = int(clip["end_time"])
    if split_time <= start_time or split_time >= end_time:
        raise EditOperationError("Split time must be inside the clip")

    left = deepcopy(clip)
    right = deepcopy(clip)
    left["end_time"] = split_time

    source_start = int(clip.get("source_start", 0))
    source_end = int(clip.get("source_end", clip["end_time"]))
    timeline_duration = end_time - start_time
    source_duration = source_end - source_start
    split_offset = round((split_time - start_time) / timeline_duration * source_duration)
    right_source_start = source_start + split_offset

    right["id"] = f"{clip.get('id', 'clip')}-right"
    right["start_time"] = split_time
    right["source_start"] = right_source_start
    left["source_end"] = right_source_start
    right["source_end"] = source_end
    return left, right


def merge_adjacent_clips(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    if left.get("source_ref_id") != right.get("source_ref_id"):
        raise EditOperationError("Merge is allowed only for clips from the same source")
    if int(left["end_time"]) != int(right["start_time"]):
        raise EditOperationError("Merge is allowed only for adjacent clips")
    if (
        left.get("source_end") is not None
        and right.get("source_start") is not None
        and int(left["source_end"]) != int(right["source_start"])
    ):
        raise EditOperationError("Merge is allowed only for source-contiguous clips")

    merged = deepcopy(left)
    merged["id"] = left.get("id", "clip")
    merged["end_time"] = int(right["end_time"])
    if left.get("source_start") is not None:
        merged["source_start"] = int(left["source_start"])
    if right.get("source_end") is not None:
        merged["source_end"] = int(right["source_end"])
    return merged


def apply_caption(
    clip: dict[str, Any],
    *,
    text: str,
    start_time: int,
    end_time: int,
    style: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not text.strip():
        raise EditOperationError("Caption text is required")
    if start_time < 0 or end_time <= start_time:
        raise EditOperationError("Caption timing is invalid")

    result = deepcopy(clip)
    properties = deepcopy(result.get("properties", {}))
    properties["caption"] = {
        "text": text,
        "start_time": start_time,
        "end_time": end_time,
        "style": deepcopy(style or {}),
    }
    result["properties"] = properties
    return result


def apply_crop(
    clip: dict[str, Any],
    *,
    top: int,
    right: int,
    bottom: int,
    left: int,
) -> dict[str, Any]:
    values = {"top": top, "right": right, "bottom": bottom, "left": left}
    if any(value < 0 or value > 100 for value in values.values()):
        raise EditOperationError("Crop margins must be between 0 and 100 percent")
    if top + bottom >= 100 or left + right >= 100:
        raise EditOperationError("Crop leaves no visible source area")

    result = deepcopy(clip)
    properties = deepcopy(result.get("properties", {}))
    properties["crop"] = values
    result["properties"] = properties
    return result
