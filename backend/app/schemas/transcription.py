"""ING-003 Transcription API schemas."""

from datetime import datetime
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
