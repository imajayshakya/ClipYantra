"""CLIP-STUDIO-001: Draft Schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


# =========================================================================
# Draft Schemas
# =========================================================================


class DraftBase(BaseModel):
    """Base draft schema."""

    title: str = Field(..., min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=10000)
    status: str = Field(default="editing", pattern="^(editing|saving|saved|save_failed|conflict|archived)$")
    timeline: dict[str, Any] = Field(default_factory=dict)
    source_map: dict[str, Any] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class DraftCreate(DraftBase):
    """Schema for creating a draft."""

    workspace_id: UUID
    story_id: UUID | None = None
    source_video_id: UUID
    candidate_id: UUID | None = None
    # created_by is filled from auth principal, not from request body
    created_by: UUID | None = None


class DraftUpdate(BaseModel):
    """Schema for updating a draft."""

    title: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=10000)
    status: str | None = Field(default=None, pattern="^(editing|saving|saved|save_failed|conflict|archived)$")
    timeline: dict[str, Any] | None = None
    source_map: dict[str, Any] | None = None
    metadata: dict[str, Any] | None = None


class DraftResponse(DraftBase):
    """Schema for draft response."""

    id: UUID
    workspace_id: UUID
    story_id: UUID | None
    source_video_id: UUID
    candidate_id: UUID | None
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DraftDetailResponse(DraftResponse):
    """Detailed draft response with relations."""

    tracks: list["TimelineTrackResponse"] = []
    versions: list["DraftVersionResponse"] = []


# =========================================================================
# Draft Version Schemas
# =========================================================================


class DraftVersionBase(BaseModel):
    """Base draft version schema."""

    title: str = Field(..., min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=10000)
    timeline: dict[str, Any] = Field(default_factory=dict)
    source_map: dict[str, Any] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class DraftVersionCreate(DraftVersionBase):
    """Schema for creating a draft version."""

    draft_id: UUID
    version: int
    created_by: UUID
    change_summary: str | None = Field(default=None, max_length=500)


class DraftVersionResponse(DraftVersionBase):
    """Schema for draft version response."""

    id: UUID
    draft_id: UUID
    version: int
    created_by: str  # Stored as string UUID in DB
    change_summary: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================================================================
# Timeline Track Schemas
# =========================================================================


class TimelineTrackBase(BaseModel):
    """Base timeline track schema."""

    track_index: int = Field(..., ge=0)
    track_type: str = Field(..., pattern="^(video|audio|captions|broll|effects)$")
    name: str | None = Field(default=None, max_length=200)
    is_enabled: bool = True
    is_locked: bool = False
    is_muted: bool = False
    is_solo: bool = False
    volume: float = Field(default=1.0, ge=0.0, le=2.0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TimelineTrackCreate(TimelineTrackBase):
    """Schema for creating a timeline track."""

    draft_id: UUID


class TimelineTrackUpdate(BaseModel):
    """Schema for updating a timeline track."""

    track_index: int | None = Field(default=None, ge=0)
    track_type: str | None = Field(default=None, pattern="^(video|audio|captions|broll|effects)$")
    name: str | None = Field(default=None, max_length=200)
    is_enabled: bool | None = None
    is_locked: bool | None = None
    is_muted: bool | None = None
    is_solo: bool | None = None
    volume: float | None = Field(default=None, ge=0.0, le=2.0)
    metadata: dict[str, Any] | None = None


class TimelineTrackResponse(TimelineTrackBase):
    """Schema for timeline track response."""

    id: UUID
    draft_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TimelineTrackWithClipsResponse(TimelineTrackResponse):
    """Timeline track response with clips."""

    clips: list["TimelineClipResponse"] = []


# =========================================================================
# Timeline Clip Schemas
# =========================================================================


class TimelineClipBase(BaseModel):
    """Base timeline clip schema."""

    clip_type: str = Field(..., pattern="^(video|audio|caption|broll|effect)$")
    source_ref_id: UUID | None = None
    source_ref_type: str | None = Field(default=None, max_length=32)
    start_time: int = Field(..., ge=0)
    end_time: int = Field(..., ge=1)
    source_start: int | None = Field(default=None, ge=0)
    source_end: int | None = Field(default=None, ge=0)
    properties: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("end_time")
    @classmethod
    def end_time_after_start_time(cls, v: int, info) -> int:
        """Ensure end_time is greater than start_time."""
        if "start_time" in info.data and v <= info.data["start_time"]:
            raise ValueError("end_time must be greater than start_time")
        return v


class TimelineClipCreate(TimelineClipBase):
    """Schema for creating a timeline clip."""

    track_id: UUID | None = None


class TimelineClipUpdate(BaseModel):
    """Schema for updating a timeline clip."""

    clip_type: str | None = Field(default=None, pattern="^(video|audio|caption|broll|effect)$")
    source_ref_id: UUID | None = None
    source_ref_type: str | None = Field(default=None, max_length=32)
    start_time: int | None = Field(default=None, ge=0)
    end_time: int | None = Field(default=None, ge=1)
    source_start: int | None = Field(default=None, ge=0)
    source_end: int | None = Field(default=None, ge=0)
    properties: dict[str, Any] | None = None
    metadata: dict[str, Any] | None = None


class ClipTrimRequest(BaseModel):
    """Request to trim a clip (update start/end time)."""

    start_time: int | None = Field(default=None, ge=0)
    end_time: int | None = Field(default=None, ge=1)


class ClipSnapRequest(BaseModel):
    """Request to snap a clip to nearest boundary."""

    target_position: int = Field(..., ge=0)
    snap_threshold: int = Field(default=1000, ge=0)


class ClipSplitRequest(BaseModel):
    """Request to split a clip at an in-range timeline position."""

    split_time: int = Field(..., ge=0)


class ClipMergeRequest(BaseModel):
    """Request to merge a clip with an adjacent right-hand clip."""

    right_clip_id: UUID


class ClipCaptionRequest(BaseModel):
    """Request to update caption text, timing, and style properties."""

    text: str = Field(..., min_length=1, max_length=5000)
    start_time: int = Field(..., ge=0)
    end_time: int = Field(..., ge=1)
    style: dict[str, Any] = Field(default_factory=dict)

    @field_validator("end_time")
    @classmethod
    def end_after_start(cls, value: int, info) -> int:
        if "start_time" in info.data and value <= info.data["start_time"]:
            raise ValueError("end_time must be greater than start_time")
        return value


class ClipCropRequest(BaseModel):
    """Request to apply crop margins as percentages."""

    top: int = Field(default=0, ge=0, le=100)
    right: int = Field(default=0, ge=0, le=100)
    bottom: int = Field(default=0, ge=0, le=100)
    left: int = Field(default=0, ge=0, le=100)

    @field_validator("left", "right", "top", "bottom")
    @classmethod
    def visible_area(cls, value: int) -> int:
        return value


class TrackSettingsUpdate(BaseModel):
    """Request to update track settings (lock, mute, solo, volume)."""

    is_locked: bool | None = None
    is_muted: bool | None = None
    is_solo: bool | None = None
    volume: float | None = Field(default=None, ge=0.0, le=2.0)


class AdjacentClipsResponse(BaseModel):
    """Response for adjacent clips query."""

    clip_before: TimelineClipResponse | None = None
    clip_after: TimelineClipResponse | None = None


class TimelineClipResponse(TimelineClipBase):
    """Schema for timeline clip response."""

    id: UUID
    track_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TimelineEditResponse(BaseModel):
    """Response for a versioned timeline edit operation."""

    clips: list[TimelineClipResponse]
    version: int


# =========================================================================
# Timeline Schemas (Composite)
# =========================================================================


class TimelineRead(BaseModel):
    """Complete timeline read response."""

    tracks: list[TimelineTrackWithClipsResponse]
    total_duration_ms: int = 0
    version: int = 0


class TimelineWrite(BaseModel):
    """Timeline write request (replace entire timeline)."""

    tracks: list["TrackWithClipsWrite"]
    expected_version: int = Field(default=0, ge=0)


class TrackWithClipsWrite(BaseModel):
    """Track with clips for write operations."""

    track_index: int = Field(..., ge=0)
    track_type: str = Field(..., pattern="^(video|audio|captions|broll|effects)$")
    name: str | None = None
    is_enabled: bool = True
    is_locked: bool = False
    volume: float = Field(default=1.0, ge=0.0, le=2.0)
    metadata: dict[str, Any] = Field(default_factory=dict)
    clips: list[TimelineClipCreate] = []


# =========================================================================
# API Request/Response Schemas
# =========================================================================


class DraftListParams(BaseModel):
    """Parameters for listing drafts."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    workspace_id: UUID | None = None
    story_id: UUID | None = None
    source_video_id: UUID | None = None
    candidate_id: UUID | None = None
    status: str | None = None


class DraftVersionListParams(BaseModel):
    """Parameters for listing draft versions."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=50)
    draft_id: UUID


class AutosaveRequest(BaseModel):
    """Autosave request payload."""

    timeline: dict[str, Any] | None = None
    source_map: dict[str, Any] | None = None
    metadata: dict[str, Any] | None = None
    version: int  # Expected version for optimistic locking


class AutosaveResponse(BaseModel):
    """Autosave response."""

    success: bool
    draft: DraftResponse | None = None
    error: str | None = None
    conflict: bool = False


class RestoreVersionRequest(BaseModel):
    """Request to restore a draft to a previous version."""

    version: int = Field(..., ge=1)
    created_by: UUID


class RestoreVersionResponse(BaseModel):
    """Restore version response."""

    success: bool
    draft: DraftResponse | None = None
    error: str | None = None


# Forward references
DraftDetailResponse.model_rebuild()
TimelineTrackWithClipsResponse.model_rebuild()
TrackWithClipsWrite.model_rebuild()
AdjacentClipsResponse.model_rebuild()