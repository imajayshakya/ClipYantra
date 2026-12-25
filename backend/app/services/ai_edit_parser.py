"""CLIP-007: deterministic allow-listed natural-language edit parser."""

import re
from typing import Any


class AIEditParseError(ValueError):
    """Raised when an instruction cannot be represented safely."""


def _parse_timecode(value: str) -> int:
    parts = value.split(":")
    if len(parts) == 2:
        return (int(parts[0]) * 60 + int(parts[1])) * 1000
    if len(parts) == 3:
        return (int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])) * 1000
    raise AIEditParseError("Unsupported timecode")


def parse_ai_edit_instruction(instruction: str) -> dict[str, Any]:
    text = instruction.strip().lower()
    if not text:
        raise AIEditParseError("Instruction is required")

    # Anchor patterns to full instruction for strict allow-list matching
    trim_match = re.fullmatch(r"trim\s+(\d+(?:\.\d+)?)\s+seconds?\s+from\s+(start|end)", text)
    if trim_match:
        seconds = float(trim_match.group(1))
        if seconds <= 0 or seconds > 300:
            raise AIEditParseError("Trim duration is outside the allowed range")
        return {
            "operation": "TrimRange",
            "start_ms": int(seconds * 1000) if trim_match.group(2) == "start" else None,
            "end_ms": None if trim_match.group(2) == "start" else int(seconds * 1000),
        }

    split_match = re.fullmatch(r"split\s+(?:at\s+)?([0-9]+:[0-9]{2}(?::[0-9]{2})?)", text)
    if split_match:
        timecode = split_match.group(1)
        parts = timecode.split(":")
        if (len(parts) == 2 and int(parts[1]) >= 60) or (
            len(parts) == 3 and (int(parts[1]) >= 60 or int(parts[2]) >= 60)
        ):
            raise AIEditParseError("Invalid timecode")
        return {"operation": "SplitAt", "time_ms": _parse_timecode(timecode)}

    aspect_match = re.fullmatch(r"(?:set\s+)?aspect\s+ratio\s+(?:to\s+)?(9:16|1:1|16:9)", text)
    if aspect_match:
        return {"operation": "SetAspectRatio", "aspect_ratio": aspect_match.group(1)}

    broll_match = re.fullmatch(r"add\s+b[- ]?roll\s+(?:at\s+)?([0-9]+:[0-9]{2}(?::[0-9]{2})?)", text)
    if broll_match:
        timecode = broll_match.group(1)
        parts = timecode.split(":")
        if (len(parts) == 2 and int(parts[1]) >= 60) or (
            len(parts) == 3 and (int(parts[1]) >= 60 or int(parts[2]) >= 60)
        ):
            raise AIEditParseError("Invalid timecode")
        return {"operation": "AddBrollCue", "time_ms": _parse_timecode(timecode)}

    gain_match = re.fullmatch(r"(?:adjust|set)\s+audio\s+gain\s+(?:by\s+)?([+-]?\d+(?:\.\d+)?)\s*d[bB]", text)
    if gain_match:
        gain = float(gain_match.group(1))
        if gain < -24 or gain > 12:
            raise AIEditParseError("Audio gain is outside the allowed range")
        return {"operation": "AdjustAudioGain", "gain_db": gain}

    raise AIEditParseError("Instruction does not map to an allow-listed operation")
