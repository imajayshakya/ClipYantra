"""ING-004: Scene detection API schemas."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


# Scene Detection Request/Response
class SceneDetectionRequest(BaseModel):
    """Request to trigger scene detection."""
    threshold: float = Field(default=0.3, ge=0.1, le=1.0, description="Scene change sensitivity threshold")
    min_scene_duration_ms: int = Field(default=1000, ge=500, description="Minimum scene duration in milliseconds")
    extract_keyframes: bool = Field(default=True, description="Whether to extract keyframes")
    keyframe_format: Literal["jpeg", "png"] = Field(default="jpeg", description="Keyframe image format")
    keyframe_quality: int = Field(default=80, ge=50, le=100, description="Keyframe quality (50-100)")


class SceneDetectionResponse(BaseModel):
    """Response after triggering scene detection."""
    job_id: str
    status: Literal["queued", "running"]
    idempotency_key: str


class SceneDetectionStatusResponse(BaseModel):
    """Scene detection job status."""
    job_id: str
    status: Literal["queued", "running", "succeeded", "failed", "cancelled"]
    progress: float | None = Field(default=None, ge=0.0, le=1.0)
    scenes_detected: int = 0
    error: str | None = None


# Scene Response Models
class SceneResponse(BaseModel):
    """Single scene response."""
    scene_id: str
    media_asset_id: str
    start_ms: int
    end_ms: int
    keyframe_asset_id: str | None = None
    keyframe_url: str | None = None
    labels: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime


class SceneListResponse(BaseModel):
    """Paginated scene list response."""
    scenes: list[SceneResponse]
    total: int
    page: int
    page_size: int


class SceneRetryRequest(BaseModel):
    """Request to retry scene detection or keyframe extraction."""
    failed_job_id: str = Field(..., description="ID of the failed job to retry")
    threshold: float | None = Field(default=None, ge=0.1, le=1.0)
    min_scene_duration_ms: int | None = Field(default=None, ge=500)
    extract_keyframes: bool | None = None
    keyframe_format: Literal["jpeg", "png"] | None = None
    keyframe_quality: int | None = Field(default=None, ge=50, le=100)

    @field_validator("failed_job_id")
    @classmethod
    def validate_failed_job_id(cls, v: str) -> str:
        """Validate that failed_job_id is a valid UUID format."""
        try:
            from uuid import UUID
            UUID(v)
        except ValueError:
            raise ValueError("failed_job_id must be a valid UUID")
        return v


class SceneKeyframeRetryRequest(BaseModel):
    """Request to re-extract keyframe for a specific scene."""
    keyframe_format: Literal["jpeg", "png"] = Field(default="jpeg")
    keyframe_quality: int = Field(default=80, ge=50, le=100)
