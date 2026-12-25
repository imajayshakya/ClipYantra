"""ING-003 Transcription API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TranscribeRequest(BaseModel):
    """Request to start transcription of a media asset."""
    model_config = ConfigDict(extra="forbid")

    provider_hint: str | None = Field(
        default=None,
        description=(
            "Explicit provider hint "
            "(e.g., 'whisperx', 'deepgram', 'groq', 'openai', 'nvidia_nim')"
        ),
    )
    language: str | None = Field(
        default=None,
        description="Language code (e.g., 'en', 'es', 'hi'). Auto-detect if not specified."
    )
    diarization: bool = Field(
        default=False,
        description="Enable speaker diarization"
    )
    word_alignments: bool = Field(
        default=False,
        description="Enable word-level timestamp alignments"
    )


class TranscriptionRequest(BaseModel):
    """Internal transcription request schema for job reservation."""
    model_config = ConfigDict(extra="forbid")

    provider_hint: str | None = Field(default=None)
    language: str | None = Field(default=None)
    diarization: bool = Field(default=False)
    word_alignments: bool = Field(default=False)


class TranscriptionRetryRequest(BaseModel):
    """Request to retry a failed transcription job."""
    model_config = ConfigDict(extra="forbid")

    failed_job_id: UUID = Field(..., description="ID of the failed transcription job to retry")


class WordAlignmentResponse(BaseModel):
    """Word-level alignment response."""
    model_config = ConfigDict(from_attributes=True)

    word: str
    start_ms: int
    end_ms: int
    confidence: float


class TranscriptSegmentResponse(BaseModel):
    """Transcript segment response."""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    sequence_index: int
    start_ms: int
    end_ms: int
    text: str
    confidence: float
    speaker: str | None = None
    word_alignments: list[WordAlignmentResponse] | None = Field(default=None, alias="word_alignments")
    words: list[WordAlignmentResponse] | None = Field(default=None, alias="word_alignments", deprecated=True)

    @property
    def ordered_words(self) -> list[WordAlignmentResponse]:
        """Return word_alignments for backward compatibility with 'words' alias."""
        return self.word_alignments or []


class TranscriptResponse(BaseModel):
    """Transcript response with metadata."""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    media_asset_id: str
    provider_name: str = Field(..., alias="provider")
    model_id: str = Field(..., alias="model")
    language: str
    full_text: str
    segment_count: int
    total_duration_ms: int
    provider_metadata: dict = Field(default_factory=dict)
    segments: list[TranscriptSegmentResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class TranscriptListResponse(BaseModel):
    """Paginated transcript list response."""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    media_asset_id: str
    provider_name: str = Field(..., alias="provider")
    model_id: str = Field(..., alias="model")
    language: str
    segment_count: int
    total_duration_ms: int
    created_at: datetime


class TranscriptionJobStatusResponse(BaseModel):
    """Transcription job status response."""
    model_config = ConfigDict(from_attributes=True)

    job_id: str | None = None
    transcript_id: str | None = None
    media_asset_id: str
    status: str  # queued, running, succeeded, failed, retrying
    progress_percent: int | None = None
    current_chunk: int | None = None
    total_chunks: int | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class TranscriptionStatusResponse(BaseModel):
    """Transcription status response for a media asset."""
    model_config = ConfigDict(from_attributes=True)

    media_asset_id: str
    source_status: str  # ready, transcribing, transcribed, transcription_failed
    transcript_id: str | None = None
    provider: str | None = None
    model: str | None = None
    language: str | None = None
    full_text: str | None = None
    segment_count: int = 0
    total_duration_ms: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


# --- TRN-002: Transcription fallback schemas ---

class FallbackAttemptRecord(BaseModel):
    """Single fallback attempt record (provider, error code, timestamp, outcome)."""
    model_config = ConfigDict(from_attributes=True)

    attempt_index: int = Field(..., description="Zero-based attempt index in the chain")
    provider: str = Field(..., description="Provider attempted")
    error_code: str | None = Field(default=None, description="Error code if the attempt failed")
    timestamp: datetime = Field(..., description="UTC timestamp of the attempt")
    outcome: str = Field(..., description="succeeded | failed | skipped")
    error_message: str | None = Field(default=None, description="Human-readable error message")


class FallbackPolicyRequest(BaseModel):
    """Request to create or update a workspace fallback policy."""
    model_config = ConfigDict(extra="forbid")

    enabled: bool = Field(default=True, description="Whether fallback is enabled for this workspace")
    provider_chain: list[str] = Field(
        default_factory=lambda: ["whisperx", "deepgram"],
        description="Ordered list of provider names to attempt as fallback",
    )
    max_attempts: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum number of providers to attempt in the chain",
    )
    retry_delay_ms: int = Field(
        default=1000,
        ge=0,
        le=60_000,
        description="Delay in milliseconds between fallback attempts",
    )


class FallbackPolicyResponse(BaseModel):
    """Response for a workspace fallback policy."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    enabled: bool
    provider_chain: list[str]
    max_attempts: int
    retry_delay_ms: int
    created_at: datetime
    updated_at: datetime


class FallbackHistoryResponse(BaseModel):
    """Response for fallback history of a transcript."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    transcript_id: str
    attempt_index: int
    provider: str
    error_code: str | None = None
    timestamp: datetime
    outcome: str
    error_message: str | None = None


class FallbackHistoryListResponse(BaseModel):
    """Paginated fallback history list response."""
    model_config = ConfigDict(from_attributes=True)

    items: list[FallbackHistoryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool


class FallbackStatusResponse(BaseModel):
    """Transcript fallback status included in transcript response."""
    model_config = ConfigDict(from_attributes=True)

    fallback_used: bool
    fallback_provider: str | None = None
    primary_provider: str | None = None
    fallback_chain: list[dict] | None = None
