"""CLIP-007: B-roll render integration with fail-soft policies."""

from typing import Literal
from app.services.broll_policy import BrollPolicy, get_broll_render_config


def apply_broll_to_render(
    policy: BrollPolicy,
    broll_assets: list[dict],
    timeline_duration: float,
    draft_metadata: dict | None = None,
) -> dict:
    """
    Apply B-roll policy to render configuration.
    
    Args:
        policy: The B-roll fail-soft policy
        broll_assets: List of B-roll asset dicts with asset_id, start_time, end_time, etc.
        timeline_duration: Total timeline duration in seconds
        draft_metadata: Draft metadata containing brollPolicy
        
    Returns:
        Render configuration dict with B-roll tracks and policy application
    """
    # Determine policy from draft metadata if not explicitly provided
    effective_policy = policy
    if draft_metadata and "brollPolicy" in draft_metadata:
        effective_policy = draft_metadata["brollPolicy"]
    
    # Check for missing B-roll assets
    missing_assets = [asset for asset in broll_assets if not asset.get("asset_id") or not asset.get("url")]
    has_missing = len(missing_assets) > 0
    
    # Get render config for each missing asset
    render_configs = []
    for asset in missing_assets:
        config = get_broll_render_config(
            effective_policy, 
            missing=True, 
            asset_id=asset.get("asset_id")
        )
        config["cue_time"] = asset.get("start_time", 0)
        config["duration"] = asset.get("end_time", 0) - asset.get("start_time", 0)
        render_configs.append(config)
    
    # Determine overall render behavior
    render_allowed = all(config.get("render", True) for config in render_configs)
    has_warnings = any(config.get("warning", False) for config in render_configs)
    has_placeholders = any(config.get("placeholder", False) for config in render_configs)
    
    return {
        "render_allowed": render_allowed,
        "warnings": has_warnings,
        "placeholders": has_placeholders,
        "broll_configs": render_configs,
        "policy": effective_policy,
        "missing_count": len(missing_assets),
    }


def validate_broll_assets(broll_assets: list[dict], timeline_duration: float) -> dict:
    """
    Validate B-roll assets against timeline bounds and rights.
    
    Returns validation result with any errors or warnings.
    """
    errors = []
    warnings = []
    
    for i, asset in enumerate(broll_assets):
        start = asset.get("start_time", 0)
        end = asset.get("end_time", 0)
        
        if start < 0:
            errors.append(f"B-roll asset {i}: start_time cannot be negative")
        if end > timeline_duration:
            errors.append(f"B-roll asset {i}: end_time exceeds timeline duration")
        if start >= end:
            errors.append(f"B-roll asset {i}: start_time must be less than end_time")
        if not asset.get("asset_id"):
            warnings.append(f"B-roll asset {i}: missing asset_id")
        if not asset.get("rights_verified"):
            warnings.append(f"B-roll asset {i}: rights not verified")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }