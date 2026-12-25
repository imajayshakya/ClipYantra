import pytest

from app.services.ai_edit_parser import AIEditParseError, parse_ai_edit_instruction


@pytest.mark.parametrize(
    ("instruction", "operation_type"),
    [
        ("trim 2 seconds from start", "TrimRange"),
        ("split at 00:30", "SplitAt"),
        ("set aspect ratio to 9:16", "SetAspectRatio"),
        ("add B-roll at 00:15", "AddBrollCue"),
        ("adjust audio gain by 3 dB", "AdjustAudioGain"),
    ],
)
def test_allowlisted_instructions_parse(instruction, operation_type):
    operation = parse_ai_edit_instruction(instruction)
    assert operation["operation"] == operation_type


def test_unknown_instruction_is_rejected():
    with pytest.raises(AIEditParseError):
        parse_ai_edit_instruction("run ffmpeg and publish this clip")


@pytest.mark.parametrize(
    "instruction",
    ["split at 00:99", "add b-roll at 00:99", "trim 400 seconds from start", "adjust audio gain by 99 dB"],
)
def test_invalid_allowlisted_values_are_rejected(instruction):
    with pytest.raises(AIEditParseError):
        parse_ai_edit_instruction(instruction)


def test_trim_instruction_has_bounded_parameters():
    operation = parse_ai_edit_instruction("trim 2 seconds from start")
    assert operation["start_ms"] == 2000
    assert operation["end_ms"] is None
