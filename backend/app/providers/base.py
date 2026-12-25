"""Base protocol and models for AI evaluation providers."""

from abc import ABC, abstractmethod
from typing import Any, List, Optional
from pydantic import BaseModel, Field, ConfigDict, model_validator


class ProviderCapability(BaseModel):
    """Capability description for an evaluation provider."""

    provider_name: str = Field(..., description="Unique provider identifier (e.g., 'gemini-4-hydrogen')")
    model_id: str = Field(..., description="Model identifier (e.g., 'gemini-4-hydrogen')")
    source: str = Field(default="direct", description="Provider source: direct, azure, vertex_ai, google_ai_studio")
    supported_modalities: List[str] = Field(
        default_factory=list,
        description="Supported input modalities: text, image, video, audio"
    )
    supported_languages: List[str] = Field(
        default_factory=list,
        description="ISO 639-1 language codes supported (e.g., 'en', 'hi', 'bn')"
    )
    max_context_tokens: int = Field(..., gt=0, description="Maximum combined input+output tokens")
    supports_structured_output: bool = Field(..., description="Native JSON schema enforcement")
    supports_streaming: bool = Field(default=False, description="Supports streaming responses")
    cost_per_1m_input_usd: float = Field(..., ge=0, description="Cost per 1M input tokens")
    cost_per_1m_output_usd: float = Field(..., ge=0, description="Cost per 1M output tokens")
    rate_limit_rpm: int = Field(..., gt=0, description="Requests per minute limit")
    rate_limit_tpm: int = Field(..., gt=0, description="Tokens per minute limit")
    data_retention: str = Field(..., description="Data retention policy description")
    zero_retention_available: bool = Field(default=False, description="Zero-retention option available")

    model_config = ConfigDict(extra="forbid")


class KeyframeInput(BaseModel):
    """Input keyframe reference for evaluation."""

    uri: str = Field(..., description="File API URI, base64 data URI, or HTTPS URL")
    mime_type: str = Field(default="image/jpeg", description="MIME type of the image")
    timestamp: Optional[float] = Field(default=None, description="Video timestamp in seconds")
    timestamp_ms: Optional[int] = Field(default=None, description="Video timestamp in milliseconds")

    model_config = ConfigDict(extra="forbid")

    @property
    def timestamp_seconds(self) -> Optional[float]:
        """Get timestamp in seconds from either field."""
        if self.timestamp is not None:
            return self.timestamp
        if self.timestamp_ms is not None:
            return self.timestamp_ms / 1000.0
        return None


class EvaluationRequest(BaseModel):
    """Request to evaluate a candidate clip."""

    candidate_id: str = Field(..., min_length=1, description="Unique candidate identifier")
    transcript: str = Field(..., min_length=10, max_length=100000, description="Transcript text")
    keyframes: List[KeyframeInput] = Field(default_factory=list, max_length=5, description="Keyframe images (max 5)")
    content_profile: str = Field(
        default="general",
        pattern="^(podcast|educational|gaming|entertainment|general)$",
        description="Content profile for evaluation criteria"
    )
    source_video_duration: float = Field(default=0, ge=0, description="Source video duration in seconds")
    source_video_id: str = Field(default="", description="Source video identifier")

    model_config = ConfigDict(extra="forbid")


class EvaluationScores(BaseModel):
    """Eight scoring dimensions (0.0 to 1.0 each)."""

    engagement_score: float = Field(..., ge=0, le=1, description="Hook potential, retention likelihood")
    clarity_score: float = Field(..., ge=0, le=1, description="Audio quality, speech clarity, coherence")
    completeness_score: float = Field(..., ge=0, le=1, description="Self-contained narrative arc")
    viral_potential_score: float = Field(..., ge=0, le=1, description="Shareability, trend alignment")
    informational_value_score: float = Field(..., ge=0, le=1, description="Educational/actionable content density")
    entertainment_value_score: float = Field(..., ge=0, le=1, description="Humor, drama, emotional resonance")
    production_quality_score: float = Field(..., ge=0, le=1, description="Visual/audio polish, editing quality")
    audience_match_score: float = Field(..., ge=0, le=1, description="Target demographic alignment")

    model_config = ConfigDict(extra="forbid")


class ClipBoundaries(BaseModel):
    """Optimal clip boundaries with rationale."""

    start_time: float = Field(..., ge=0, description="Start timestamp in seconds")
    end_time: float = Field(..., ge=0, description="End timestamp in seconds")
    rationale: str = Field(..., min_length=8, max_length=500, description="Boundary selection rationale")

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_times(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be greater than start_time")
        return self


class EvaluationResult(BaseModel):
    """Validated evaluation result from provider."""

    candidate_id: str
    scores: EvaluationScores
    clip_boundaries: ClipBoundaries
    overall_rationale: str = Field(..., min_length=14, max_length=1000)
    confidence: float = Field(..., ge=0, le=1)
    model_id: str
    input_tokens: int = Field(..., ge=0)
    output_tokens: int = Field(..., ge=0)
    latency_ms: int = Field(..., ge=0)

    model_config = ConfigDict(extra="forbid")


class CapabilityError(Exception):
    """Raised when provider lacks required capability."""

    def __init__(self, message: str, provider_id: str, capability: str, missing_capability: str = None):
        self.provider_id = provider_id
        self.capability = capability
        self.missing_capability = missing_capability or capability
        super().__init__(message)


class EvaluationProvider(ABC):
    """Abstract base class for evaluation providers."""

    @property
    @abstractmethod
    def capability(self) -> ProviderCapability:
        """Return provider capability description."""
        ...

    @abstractmethod
    async def evaluate(self, request: EvaluationRequest) -> EvaluationResult:
        """Evaluate a candidate clip."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Check provider availability and credentials."""
        ...


# =========================================================================
# AI-STORY-STUDIO-FOUNDATION-v1: Story Generation Provider Protocol
# =========================================================================


class StoryGenerationRequest(BaseModel):
    """Request for story generation."""

    generation_type: str = Field(..., pattern="^(outline|beats|characters|dialogue|full|refine)$")
    prompt: str = Field(..., min_length=1, max_length=100000)
    context: dict[str, Any] = Field(default_factory=dict)
    story_metadata: dict[str, Any] = Field(default_factory=dict)
    existing_content: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(extra="forbid")


class StoryGenerationResponse(BaseModel):
    """Response from story generation."""

    content: str
    parsed_output: dict[str, Any] | None = None
    tokens_input: int = Field(..., ge=0)
    tokens_output: int = Field(..., ge=0)
    cost_estimate_usd: float = Field(..., ge=0)
    latency_ms: int = Field(..., ge=0)
    model_id: str
    confidence: float = Field(default=1.0, ge=0, le=1)

    model_config = ConfigDict(extra="forbid")


class StoryGenerationCapability(BaseModel):
    """Capability description for a story generation provider."""

    provider_name: str = Field(..., description="Unique provider identifier")
    model_id: str = Field(..., description="Model identifier")
    supported_generation_types: list[str] = Field(
        default_factory=lambda: ["outline", "beats", "characters", "dialogue", "full", "refine"],
        description="Supported generation types"
    )
    max_context_tokens: int = Field(..., gt=0, description="Maximum combined input+output tokens")
    supports_structured_output: bool = Field(..., description="Native JSON schema enforcement")
    supports_streaming: bool = Field(default=False, description="Supports streaming responses")
    cost_per_1m_input_usd: float = Field(..., ge=0, description="Cost per 1M input tokens")
    cost_per_1m_output_usd: float = Field(..., ge=0, description="Cost per 1M output tokens")
    rate_limit_rpm: int = Field(..., gt=0, description="Requests per minute limit")
    rate_limit_tpm: int = Field(..., gt=0, description="Tokens per minute limit")
    supported_languages: list[str] = Field(
        default_factory=list,
        description="ISO 639-1 language codes supported"
    )

    model_config = ConfigDict(extra="forbid")


class StoryGenerationProvider(ABC):
    """Abstract base class for story generation providers."""

    @property
    @abstractmethod
    def capability(self) -> StoryGenerationCapability:
        """Return provider capability description."""
        ...

    @abstractmethod
    async def generate(self, request: StoryGenerationRequest) -> StoryGenerationResponse:
        """Generate story content."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Check provider availability and credentials."""
        ...