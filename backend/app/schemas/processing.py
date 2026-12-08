"""Frozen PROC-001 processing and candidate API schemas."""

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.api.schemas import ContentProfile


class DurationPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min_seconds: Annotated[float | None, Field(default=None, gt=0)] = None
    max_seconds: Annotated[float | None, Field(default=None, gt=0)] = None

    @model_validator(mode="after")
    def ordered_bounds(self) -> "DurationPolicy":
        if (
            self.min_seconds is not None
            and self.max_seconds is not None
            and self.min_seconds > self.max_seconds
        ):
            raise ValueError("min_seconds must not exceed max_seconds")
        return self


class ProcessingJobCreateRequest(BaseModel):
    """Request body for POST /sources/{id}/process."""

    model_config = ConfigDict(extra="forbid")

    source_video_id: str
    content_profile: ContentProfile
    language_policy: Literal["auto"] = "auto"
    duration_policy: DurationPolicy = Field(default_factory=DurationPolicy)
    routing_override: dict[str, Any] | None = None
    output_presets: list[Literal["vertical_9_16"]] = Field(
        default_factory=lambda: ["vertical_9_16"], min_length=1
    )


class ScoreBreakdown(BaseModel):
    """Candidate score breakdown; null means evaluation has not occurred."""

    model_config = ConfigDict(extra="forbid")

    standalone: float | None = None
    context: float | None = None
    payoff: float | None = None


class ProviderEvaluation(BaseModel):
    """Recorded provider evaluation evidence."""

    model_config = ConfigDict(extra="forbid")

    provider: str
    model: str
    scores: dict[str, Any]
    raw_output_ref: str | None = None
    latency_ms: int
    cost_estimate_usd: float | None = None


class CandidateResponse(BaseModel):
    """Candidate response for GET /sources/{id}/candidates."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str
    source_video_id: str
    start_source_ms: int
    end_source_ms: int
    category: str
    status: str
    score_breakdown: ScoreBreakdown
    rationale: str
    transcript_excerpt: str
    provider_evaluations: list[ProviderEvaluation] = Field(default_factory=list)


class CandidateListResponse(BaseModel):
    """Paginated candidate list response."""

    model_config = ConfigDict(extra="forbid")

    items: list[CandidateResponse]
    total: int
    next_cursor: str | None = None


class ProcessingJobResponse(BaseModel):
    """Frozen processing job response."""

    model_config = ConfigDict(extra="forbid")

    job_id: str
    source_video_id: str
    status: str
    progress_percent: int | None = None
    current_stage: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: dict[str, Any] | None = None
    status_url: str
    events_url: str


class JobEvent(BaseModel):
    """Job event for GET /jobs/{id}/events."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    job_id: str
    event_type: str
    payload: dict[str, Any]
    created_at: datetime


class JobEventsResponse(BaseModel):
    """Job events list response."""

    model_config = ConfigDict(extra="forbid")

    items: list[JobEvent]
    total: int
    next_cursor: str | None = None


class ErrorResponse(BaseModel):
    """Canonical top-level error response."""

    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    request_id: str
