"""AI-STORY-STUDIO-FOUNDATION-v1: Story Schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# =========================================================================
# StoryTemplate Schemas
# =========================================================================


class StoryTemplateBase(BaseModel):
    """Base story template schema."""

    name: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    category: str | None = Field(default=None, max_length=100)
    structure: dict[str, Any] = Field(default_factory=dict)
    default_characters: list[dict[str, Any]] = Field(default_factory=list)
    default_beats: list[dict[str, Any]] = Field(default_factory=list)
    is_public: bool = False
    is_system: bool = False


class StoryTemplateCreate(StoryTemplateBase):
    """Schema for creating a story template."""

    workspace_id: UUID | None = None


class StoryTemplateUpdate(BaseModel):
    """Schema for updating a story template."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    category: str | None = Field(default=None, max_length=100)
    structure: dict[str, Any] | None = None
    default_characters: list[dict[str, Any]] | None = None
    default_beats: list[dict[str, Any]] | None = None
    is_public: bool | None = None
    is_system: bool | None = None


class StoryTemplateResponse(StoryTemplateBase):
    """Schema for story template response."""

    id: UUID
    workspace_id: UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================================================================
# Story Schemas (matching models.py)
# =========================================================================


class StoryBase(BaseModel):
    """Base story schema."""

    title: str = Field(..., min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=10000)
    content_profile: str = Field(..., pattern="^(screenplay|novel|short_story|series)$")
    status: str = Field(default="draft", pattern="^(draft|generating|review|approved|archived)$")
    generation_config: dict[str, Any] = Field(default_factory=dict)


class StoryCreate(StoryBase):
    """Schema for creating a story."""

    workspace_id: UUID
    template_id: UUID | None = None
    media_asset_ids: list[UUID] = Field(default_factory=list)


class StoryUpdate(BaseModel):
    """Schema for updating a story."""

    title: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=10000)
    content_profile: str | None = Field(default=None, pattern="^(screenplay|novel|short_story|series)$")
    status: str | None = Field(default=None, pattern="^(draft|generating|review|approved|archived)$")
    generation_config: dict[str, Any] | None = None


class StoryResponse(StoryBase):
    """Schema for story response."""

    id: UUID
    workspace_id: UUID
    template_id: UUID | None
    version: int
    media_asset_ids: list[UUID]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StoryDetailResponse(StoryResponse):
    """Detailed story response with relations."""

    template: StoryTemplateResponse | None = None
    characters: list["StoryCharacterResponse"] = []
    beats: list["StoryBeatResponse"] = []
    generations: list["StoryGenerationResponse"] = []


# =========================================================================
# StoryCharacter Schemas
# =========================================================================


class StoryCharacterBase(BaseModel):
    """Base story character schema."""

    name: str = Field(..., min_length=1, max_length=200)
    role: str = Field(default="supporting", max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    traits: dict[str, Any] = Field(default_factory=dict)
    voice_reference_key: str | None = Field(default=None, max_length=500)
    visual_reference_key: str | None = Field(default=None, max_length=500)
    metadata: dict[str, Any] = Field(default_factory=dict)


class StoryCharacterCreate(StoryCharacterBase):
    """Schema for creating a story character (library character)."""

    workspace_id: UUID


class StoryCharacterUpdate(BaseModel):
    """Schema for updating a story character."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    role: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    traits: dict[str, Any] | None = None
    voice_reference_key: str | None = Field(default=None, max_length=500)
    visual_reference_key: str | None = Field(default=None, max_length=500)
    metadata: dict[str, Any] | None = None


class StoryCharacterResponse(StoryCharacterBase):
    """Schema for story character response."""

    id: UUID
    workspace_id: UUID
    story_id: UUID | None
    sort_order: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AddCharacterToStoryRequest(BaseModel):
    """Schema for adding a character to a story."""

    character_id: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=200)
    role: str = Field(default="supporting", max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    traits: dict[str, Any] = Field(default_factory=dict)
    voice_reference_key: str | None = Field(default=None, max_length=500)
    visual_reference_key: str | None = Field(default=None, max_length=500)
    metadata: dict[str, Any] = Field(default_factory=dict)


# =========================================================================
# StoryBeat Schemas
# =========================================================================


class StoryBeatBase(BaseModel):
    """Base story beat schema."""

    position: int = Field(..., ge=0)
    beat_type: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=5000)
    content: str | None = Field(default=None, max_length=10000)
    characters: list[str] = Field(default_factory=list)
    location: str | None = Field(default=None, max_length=200)
    time_of_day: str | None = Field(default=None, max_length=50)
    duration_estimate_minutes: int | None = Field(default=None, ge=0)
    candidate_id: UUID | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class StoryBeatCreate(StoryBeatBase):
    """Schema for creating a story beat."""

    story_id: UUID


class StoryBeatUpdate(BaseModel):
    """Schema for updating a story beat."""

    position: int | None = Field(default=None, ge=0)
    beat_type: str | None = Field(default=None, min_length=1, max_length=64)
    title: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=5000)
    content: str | None = Field(default=None, max_length=10000)
    characters: list[str] | None = None
    location: str | None = Field(default=None, max_length=200)
    time_of_day: str | None = Field(default=None, max_length=50)
    duration_estimate_minutes: int | None = Field(default=None, ge=0)
    candidate_id: UUID | None = None
    metadata: dict[str, Any] | None = None


class StoryBeatResponse(StoryBeatBase):
    """Schema for story beat response."""

    id: UUID
    story_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StoryBeatReorder(BaseModel):
    """Schema for reordering story beats."""

    beat_id: UUID
    position: int


class StoryBeatCandidateLink(BaseModel):
    """Schema for linking a candidate to a beat."""

    candidate_id: UUID


# =========================================================================
# StoryGeneration Schemas
# =========================================================================


class StoryGenerationBase(BaseModel):
    """Base story generation schema."""

    provider: str = Field(..., min_length=1, max_length=64)
    model: str = Field(..., min_length=1, max_length=128)
    prompt_version: str = Field(..., min_length=1, max_length=64)
    input_payload: dict[str, Any] = Field(default_factory=dict)


class StoryGenerationCreate(StoryGenerationBase):
    """Schema for creating a story generation."""

    story_id: UUID


class StoryGenerationUpdate(BaseModel):
    """Schema for updating a story generation."""

    status: str | None = Field(default=None, pattern="^(pending|running|completed|failed)$")
    output_payload: dict[str, Any] | None = None
    error_message: str | None = None
    tokens_used: int | None = Field(default=None, ge=0)
    cost_usd: float | None = Field(default=None, ge=0)


class StoryGenerationResponse(StoryGenerationBase):
    """Schema for story generation response."""

    id: UUID
    story_id: UUID
    status: str
    output_payload: dict[str, Any] | None
    error_message: str | None
    tokens_used: int | None
    cost_usd: float | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================================================================
# Generation API Schemas (STORY-002)
# =========================================================================


class StoryGenerationRequest(BaseModel):
    """Request to generate story content."""

    template_id: UUID | None = None
    candidate_media_asset_ids: list[UUID] | None = None
    provider: str | None = None
    model: str | None = None
    custom_instructions: str | None = None
    additional_context: dict[str, Any] | None = None


class StoryGenerationResponse(BaseModel):
    """Response from triggering generation - includes job_id for SSE polling."""

    job_id: UUID
    status: str
    message: str
    sse_url: str


class StoryGenerationStatusResponse(BaseModel):
    """SSE event for generation status."""

    type: str  # "progress" | "complete" | "error"
    job_id: str
    status: str
    stage: str | None = None
    progress: int | None = None
    error: dict | None = None
    generation_id: str | None = None


class StoryRegenerateRequest(BaseModel):
    """Request to regenerate story with modified parameters."""

    template_id: UUID | None = None
    candidate_media_asset_ids: list[UUID] | None = None
    provider: str | None = None
    model: str | None = None
    custom_instructions: str | None = None
    additional_context: dict[str, Any] | None = None


# =========================================================================
# Pagination/Response Schemas
# =========================================================================


class StoryListParams(BaseModel):
    """Parameters for listing stories."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    status: str | None = None
    content_profile: str | None = None
    workspace_id: UUID | None = None


class TemplateListParams(BaseModel):
    """Parameters for listing templates."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    workspace_id: UUID | None = None
    category: str | None = None
    is_public: bool | None = None
    is_system: bool | None = None


class PaginatedResponse(BaseModel):
    """Generic paginated response."""

    items: list[Any]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool

    @classmethod
    def create(cls, items: list[Any], total: int, params: "PaginationParams") -> "PaginatedResponse":
        total_pages = (total + params.page_size - 1) // params.page_size
        return cls(
            items=items,
            total=total,
            page=params.page,
            page_size=params.page_size,
            total_pages=total_pages,
            has_next=params.page < total_pages,
            has_prev=params.page > 1,
        )


class PaginationParams(BaseModel):
    """Pagination parameters."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


# =========================================================================
# Composite/Request/Response Schemas
# =========================================================================


class StoryWithRelationsResponse(StoryResponse):
    """Story with beats and characters."""

    beats: list[StoryBeatResponse] = []
    characters: list[StoryCharacterResponse] = []


class StoryGenerationConfigRequest(BaseModel):
    """Legacy request to generate story content."""

    config: dict[str, Any] = Field(default_factory=dict)


# =========================================================================
# Export Schemas (STORY-004)
# =========================================================================


class ClipStudioExportRequest(BaseModel):
    """Request to export story as Clip Studio spec."""

    format: str = Field(default="clip_studio_json", pattern="^clip_studio_json$")
    include_captions: bool = True
    include_broll: bool = True
    include_effects: bool = False


class ClipStudioExportResponse(BaseModel):
    """Clip Studio export response."""

    spec: dict[str, Any]
    metadata: dict[str, Any]
    download_url: str | None = None


class ExportMetadataResponse(BaseModel):
    """Export metadata response."""

    version: str
    generated_at: datetime
    source_story_id: str
    source_story_title: str
    source_story_version: int
    source_references: dict[str, list[str]]
    beat_count: int
    character_count: int
    candidate_count: int
    total_duration_seconds: float
    warnings: list[str]


class StoryExportRequest(BaseModel):
    """Request to export story (legacy)."""

    format: str = Field(..., pattern="^(markdown|pdf|json|fountain|final_draft)$")


class StoryExportResponse(BaseModel):
    """Story export response (legacy)."""

    download_url: str


class BeatCanvasState(BaseModel):
    """Beat canvas state for drag-drop."""

    beats: list[StoryBeatResponse]
    connections: list[dict[str, Any]] = Field(default_factory=list)
    viewport: dict[str, float] = Field(default_factory=dict)


class CharacterLibraryResponse(BaseModel):
    """Character library response."""

    characters: list[StoryCharacterResponse]
    total: int
    page: int
    page_size: int


class TemplateLibraryResponse(BaseModel):
    """Template library response."""

    templates: list[StoryTemplateResponse]
    total: int
    page: int
    page_size: int


# =========================================================================
# Legacy/Compatibility Schemas
# =========================================================================


class BeatTemplate(BaseModel):
    """Beat template for story structure."""

    id: str
    title: str
    description: str
    act_number: int
    beat_number: int
    estimated_duration_seconds: int | None = None


class StoryStructure(BaseModel):
    """Story structure definition."""

    acts: int
    beats_per_act: list[int]
    total_beats: int
    beat_templates: list[BeatTemplate] = []


# Forward references
StoryDetailResponse.model_rebuild()