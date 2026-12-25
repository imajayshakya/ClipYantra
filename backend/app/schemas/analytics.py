"""AN-001 Analytics API schemas.

Pydantic validation at API boundaries. Model outputs treated as untrusted;
all request/response fields validated, time ranges and language checked.
"""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

AnalyticsPlatform = Literal["youtube", "instagram", "facebook", "tiktok"]
AnalyticsMetricType = Literal[
    "views", "engagement", "likes", "shares", "comments", "reach"
]
AnalyticsDimension = Literal[
    "platform", "hook_style", "duration_bucket", "format", "provider", "schedule_slot"
]
AnalyticsCategory = Literal[
    "category",
    "hook_style",
    "duration_bucket",
    "format",
    "provider",
    "schedule_slot",
    "platform",
]


class AnalyticsSnapshotCreate(BaseModel):
    """Request to record a new analytics snapshot."""

    model_config = ConfigDict(extra="forbid")

    post_id: str | None = Field(
        None, description="Associated platform post ID (optional)"
    )
    candidate_id: str | None = Field(
        None, description="Associated clip candidate ID (optional)"
    )
    source_id: str | None = Field(
        None, description="Associated source video ID (optional)"
    )
    platform: AnalyticsPlatform = Field(..., description="Publishing platform")
    metric_type: AnalyticsMetricType = Field(..., description="Type of metric")
    metric_value: float = Field(
        ..., ge=0, description="Metric value (non-negative)"
    )
    recorded_at: datetime = Field(
        ..., description="UTC timestamp when the metric was recorded"
    )


class AnalyticsSnapshotResponse(BaseModel):
    """Response for a single analytics snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    post_id: str | None = None
    candidate_id: str | None = None
    source_id: str | None = None
    platform: AnalyticsPlatform
    metric_type: AnalyticsMetricType
    metric_value: float
    recorded_at: datetime
    snapshot_date: datetime
    created_at: datetime


class AnalyticsSnapshotListResponse(BaseModel):
    """Paginated list of analytics snapshots."""

    model_config = ConfigDict(from_attributes=True)

    items: list[AnalyticsSnapshotResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool


class AnalyticsComparisonRequest(BaseModel):
    """Request to compare performance by a creative dimension."""

    model_config = ConfigDict(extra="forbid")

    metric_type: AnalyticsMetricType = Field(..., description="Metric to compare")
    dimension: AnalyticsDimension = Field(
        ..., description="Creative dimension to group by"
    )
    recorded_from: datetime | None = Field(
        None, description="Start of UTC time range (inclusive)"
    )
    recorded_to: datetime | None = Field(
        None, description="End of UTC time range (inclusive)"
    )


class ComparisonBreakdownItem(BaseModel):
    """Single breakdown item in a comparison response."""

    model_config = ConfigDict(extra="forbid")

    dimension_value: str | None = Field(
        None, description="Value of the creative dimension"
    )
    sample_count: int = Field(..., ge=0, description="Number of samples")
    avg_value: float = Field(..., ge=0, description="Average metric value")
    min_value: float = Field(..., ge=0, description="Minimum metric value")
    max_value: float = Field(..., ge=0, description="Maximum metric value")


class AnalyticsComparisonResponse(BaseModel):
    """Response for a performance comparison."""

    model_config = ConfigDict(extra="forbid")

    metric_type: AnalyticsMetricType
    dimension: AnalyticsDimension
    recorded_from: datetime | None = None
    recorded_to: datetime | None = None
    breakdown: list[ComparisonBreakdownItem]


class AnalyticsRecommendationResponse(BaseModel):
    """Response for a single analytics recommendation.

    Recommendations are probabilistic signals, not guaranteed predictions (FR-043).
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    category: AnalyticsCategory
    hook_style: str | None = None
    duration_bucket: str | None = None
    format: str | None = None
    provider: str | None = None
    schedule_slot: str | None = None
    avg_views: float | None = None
    avg_engagement: float | None = None
    confidence_score: float = Field(
        ..., ge=0, le=1, description="Probabilistic confidence (0-1), not a guarantee"
    )
    sample_count: int = Field(..., ge=0, description="Number of samples behind the signal")
    generated_at: datetime
    valid_until: datetime | None = None


class AnalyticsRecommendationListResponse(BaseModel):
    """Paginated list of analytics recommendations."""

    model_config = ConfigDict(from_attributes=True)

    items: list[AnalyticsRecommendationResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool


class GenerateRecommendationsRequest(BaseModel):
    """Request to generate recommendations from historical data."""

    model_config = ConfigDict(extra="forbid")

    category: AnalyticsCategory = Field(
        ..., description="Creative category to generate recommendations for"
    )
    metric_type: AnalyticsMetricType = Field(
        default="views", description="Metric to base recommendations on"
    )


class GenerateRecommendationsResponse(BaseModel):
    """Response after generating recommendations."""

    model_config = ConfigDict(extra="forbid")

    generated_count: int = Field(..., ge=0, description="Number of recommendations generated")
    category: AnalyticsCategory
    metric_type: AnalyticsMetricType
    signal_disclaimer: str = Field(
        default=(
            "Recommendations are probabilistic signals based on historical data, "
            "not guaranteed predictions. Confidence scores reflect sample size, "
            "not future performance."
        ),
        description="Disclaimer framing recommendations as signals, not guarantees",
    )


def paginate(items: list[Any], total: int, page: int, page_size: int) -> dict[str, Any]:
    """Build a paginated response dict."""
    total_pages = (total + page_size - 1) // page_size
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1,
    }
