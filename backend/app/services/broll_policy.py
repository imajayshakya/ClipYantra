"""CLIP-007: deterministic optional B-roll fail-soft policy."""

from typing import Literal


BrollPolicy = Literal["skip", "placeholder", "error"]


def apply_broll_policy(policy: BrollPolicy, *, missing: bool) -> dict[str, bool]:
    if not missing:
        return {"render": True, "warning": False}
    if policy == "skip":
        return {"render": True, "warning": True}
    if policy == "placeholder":
        return {"render": True, "warning": True, "placeholder": True}
    if policy == "error":
        return {"render": False, "warning": True}
    raise ValueError("Unsupported B-roll policy")


def get_broll_render_config(policy: BrollPolicy, missing: bool, asset_id: str | None = None) -> dict:
    """Get render configuration for B-roll based on policy and asset availability."""
    result = apply_broll_policy(policy, missing=missing)
    if missing and asset_id:
        result["asset_id"] = asset_id
    return result
