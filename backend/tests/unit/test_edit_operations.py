import pytest

from app.services.edit_operations import (
    EditOperationError,
    apply_caption,
    apply_crop,
    merge_adjacent_clips,
    split_clip,
    trim_clip,
)


def test_trim_clip_updates_bounds_and_preserves_source():
    result = trim_clip(
        {"start_time": 1000, "end_time": 5000, "source_start": 2000, "source_end": 6000},
        start_time=1500,
        end_time=4500,
    )
    assert result["start_time"] == 1500
    assert result["end_time"] == 4500
    assert result["source_start"] == 2500
    assert result["source_end"] == 5500


@pytest.mark.parametrize(
    ("start_time", "end_time"),
    [(5000, 5000), (4500, 4000), (0, 100)],
)
def test_trim_clip_rejects_invalid_bounds(start_time, end_time):
    with pytest.raises(EditOperationError):
        trim_clip({"start_time": 1000, "end_time": 5000}, start_time=start_time, end_time=end_time)


def test_trim_clip_scales_source_bounds():
    result = trim_clip(
        {"start_time": 0, "end_time": 10000, "source_start": 5000, "source_end": 15000},
        start_time=2500,
        end_time=7500,
    )
    assert result["source_start"] == 7500
    assert result["source_end"] == 12500


def test_split_clip_returns_left_and_right_clips():
    left, right = split_clip(
        {"id": "clip-1", "start_time": 1000, "end_time": 5000, "source_start": 2000, "source_end": 6000},
        split_time=3000,
    )
    assert left["end_time"] == 3000
    assert right["id"] == "clip-1-right"
    assert right["start_time"] == 3000
    assert right["source_start"] == 4000


def test_split_clip_rejects_outside_bounds():
    with pytest.raises(EditOperationError):
        split_clip({"start_time": 1000, "end_time": 5000}, split_time=5000)


def test_split_clip_scales_source_bounds():
    left, right = split_clip(
        {"id": "clip-1", "start_time": 0, "end_time": 10000, "source_start": 5000, "source_end": 15000},
        split_time=2500,
    )
    assert left["source_end"] == 7500
    assert right["source_start"] == 7500


def test_merge_adjacent_clips_requires_same_source_and_contiguity():
    with pytest.raises(EditOperationError):
        merge_adjacent_clips(
            {"id": "a", "source_ref_id": "source-a", "start_time": 1000, "end_time": 3000},
            {"id": "b", "source_ref_id": "source-b", "start_time": 3000, "end_time": 5000},
        )


def test_merge_adjacent_clips_requires_source_contiguity():
    with pytest.raises(EditOperationError):
        merge_adjacent_clips(
            {"id": "a", "source_ref_id": "source-a", "start_time": 1000, "end_time": 3000, "source_start": 10, "source_end": 20},
            {"id": "b", "source_ref_id": "source-a", "start_time": 3000, "end_time": 5000, "source_start": 21, "source_end": 30},
        )


def test_merge_adjacent_clips_returns_merged_bounds():
    result = merge_adjacent_clips(
        {"id": "a", "source_ref_id": "source-a", "start_time": 1000, "end_time": 3000, "source_start": 10, "source_end": 20},
        {"id": "b", "source_ref_id": "source-a", "start_time": 3000, "end_time": 5000, "source_start": 20, "source_end": 30},
    )
    assert result["start_time"] == 1000
    assert result["end_time"] == 5000
    assert result["source_start"] == 10
    assert result["source_end"] == 30


def test_caption_and_crop_properties_are_validated():
    caption = apply_caption({}, text="Hello", start_time=1000, end_time=3000, style={"preset": "9:16"})
    crop = apply_crop(caption, top=5, right=5, bottom=5, left=5)
    assert caption["properties"]["caption"]["text"] == "Hello"
    assert crop["properties"]["crop"] == {"top": 5, "right": 5, "bottom": 5, "left": 5}


def test_caption_rejects_invalid_timing():
    with pytest.raises(EditOperationError):
        apply_caption({}, text="Hello", start_time=3000, end_time=3000)
