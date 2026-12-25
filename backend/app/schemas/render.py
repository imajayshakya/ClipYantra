"""CLIP-STUDIO-008: Render schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RenderCreate(BaseModel):
    """Request to create a render for a draft."""

    variant: str = Field(..., description="Export variant: 9:16, 1:1, or 16:9")
    output_dir: str | None = Field(
        None, description="Optional output directory override"
    )


class RenderVariantRead(BaseModel):
    """Render variant read schema."""

    id: UUID
    render_id: UUID
    variant: str
    width: int
    height: int
    aspect_ratio: str
    file_path: str | None = None
    storage_key: str | None = None
    file_size_bytes: int | None = None
    duration_ms: int | None = None
    validation_passed: bool
    qa_details: dict[str, Any]
    ffmpeg_command: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RenderRead(BaseModel):
    """Render read schema."""

    id: UUID
    draft_id: UUID
    version: int
    status: str
    variant: str
    file_path: str | None = None
    storage_key: str | None = None
    file_size_bytes: int | None = None
    duration_ms: int | None = None
    validation_passed: bool
    qa_details: dict[str, Any]
    ffmpeg_command: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
    variants: list[RenderVariantRead] = []

    model_config = ConfigDict(from_attributes=True)


class RenderListResponse(BaseModel):
    """List of renders for a draft."""

    renders: list[RenderRead]
    total: int


class RenderValidationDetail(BaseModel):
    """Single validation check detail."""

    name: str
    passed: bool
    expected: str
    actual: str
    message: str


class RenderVariantDetail(BaseModel):
    """Variant detail with validation status."""

    variant: str
    width: int
    height: int
    aspect_ratio: str
    validation_passed: bool
    qa_details: dict[str, Any]
    validation_checks: list[RenderValidationDetail] = []
    file_path: str | None = None
    file_size_bytes: int | None = None
    duration_ms: int | None = None
