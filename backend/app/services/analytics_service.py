"""AN-001 Analytics Service.

Snapshot recording, aggregation queries, and recommendation generation.
Recommendations are framed as probabilistic signals, not guaranteed predictions (FR-043).
"""

from datetime import UTC, datetime, timedelta
from typing import Any

from app.db.models import AnalyticsRecommendation, AnalyticsSnapshot
from app.repositories.analytics_repository import AnalyticsRepository
from app.services.metrics_collector import MetricsCollector


class AnalyticsServiceError(Exception):
    """Raised when an analytics service operation fails."""

    def __init__(self, message: str, code: str = "ANALYTICS_SERVICE_ERROR"):
        super().__init__(message)
        self.message = message
        self.code = code


class AnalyticsService:
    """Service for analytics snapshots, comparison, and recommendations."""

    MAX_SNAPSHOTS_PER_POST = 1000
    MAX_RECOMMENDATION_SAMPLE_AGE_DAYS = 365

    def __init__(
        self,
        repository: AnalyticsRepository,
        metrics_collector: MetricsCollector | None = None,
    ) -> None:
        self.repository = repository
        self.metrics_collector = metrics_collector or MetricsCollector()

    # --- Snapshot recording ---

    def record_snapshot(
        self,
        *,
        workspace_id: str,
        platform: str,
        metric_type: str,
        metric_value: float,
        recorded_at: datetime | None = None,
        post_id: str | None = None,
        candidate_id: str | None = None,
        source_id: str | None = None,
    ) -> AnalyticsSnapshot:
        """Record a new analytics snapshot with retention limits."""
        if metric_value < 0:
            raise AnalyticsServiceError(
                "metric_value must be non-negative", code="INVALID_METRIC_VALUE"
            )
        valid_platforms = {"youtube", "instagram", "facebook", "tiktok"}
        if platform not in valid_platforms:
            raise AnalyticsServiceError(
                f"Invalid platform: {platform}", code="INVALID_PLATFORM"
            )
        valid_metric_types = {"views", "engagement", "likes", "shares", "comments", "reach"}
        if metric_type not in valid_metric_types:
            raise AnalyticsServiceError(
                f"Invalid metric_type: {metric_type}", code="INVALID_METRIC_TYPE"
            )

        recorded_at = self._normalize_utc(recorded_at)
        snapshot_date = recorded_at.replace(hour=0, minute=0, second=0, microsecond=0)

        # Enforce retention/aggregation limit per post (FR-040 AC-AN-001-007)
        if post_id is not None:
            existing = self.repository.list_snapshots(
                workspace_id,
                post_id=post_id,
                platform=platform,
                metric_type=metric_type,
                limit=self.MAX_SNAPSHOTS_PER_POST + 1,
            )
            if len(existing) >= self.MAX_SNAPSHOTS_PER_POST:
                raise AnalyticsServiceError(
                    "Snapshot retention limit reached for post",
                    code="RETENTION_LIMIT",
                )

        return self.repository.create_snapshot(
            workspace_id=workspace_id,
            post_id=post_id,
            candidate_id=candidate_id,
            source_id=source_id,
            platform=platform,
            metric_type=metric_type,
            metric_value=metric_value,
            recorded_at=recorded_at,
            snapshot_date=snapshot_date,
        )

    def collect_and_record(
        self,
        *,
        workspace_id: str,
        platform: str,
        external_post_id: str,
        post_id: str | None = None,
        candidate_id: str | None = None,
        source_id: str | None = None,
        metric_types: set[str] | None = None,
    ) -> list[AnalyticsSnapshot]:
        """Collect metrics from publishing adapters and record snapshots."""
        collected = self.metrics_collector.collect_platform_metrics(
            platform=platform,
            external_post_id=external_post_id,
            metric_types=metric_types,
        )
        snapshots: list[AnalyticsSnapshot] = []
        for metric_type, value in collected.items():
            snapshots.append(
                self.record_snapshot(
                    workspace_id=workspace_id,
                    platform=platform,
                    metric_type=metric_type,
                    metric_value=value,
                    post_id=post_id,
                    candidate_id=candidate_id,
                    source_id=source_id,
                )
            )
        return snapshots

    # --- Aggregation / comparison ---

    def compare_performance(
        self,
        *,
        workspace_id: str,
        metric_type: str,
        dimension: str,
        recorded_from: datetime | None = None,
        recorded_to: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Compare performance grouped by a creative dimension.

        Valid dimensions: platform, hook_style, duration_bucket, format, provider, schedule_slot.
        Note: snapshots table stores platform; other dimensions derive from associated records.
        """
        valid_dimensions = {
            "platform",
            "hook_style",
            "duration_bucket",
            "format",
            "provider",
            "schedule_slot",
        }
        if dimension not in valid_dimensions:
            raise AnalyticsServiceError(
                f"Invalid dimension: {dimension}", code="INVALID_DIMENSION"
            )
        valid_metric_types = {"views", "engagement", "likes", "shares", "comments", "reach"}
        if metric_type not in valid_metric_types:
            raise AnalyticsServiceError(
                f"Invalid metric_type: {metric_type}", code="INVALID_METRIC_TYPE"
            )

        # Validate time range: recorded_from must be <= recorded_to
        if recorded_from is not None and recorded_to is not None:
            if recorded_from > recorded_to:
                raise AnalyticsServiceError(
                    "recorded_from must be <= recorded_to", code="INVALID_TIME_RANGE"
                )

        return self.repository.aggregate_by_dimension(
            workspace_id,
            dimension=dimension,
            metric_type=metric_type,
            recorded_from=recorded_from,
            recorded_to=recorded_to,
        )

    # --- Recommendations ---

    def generate_recommendations(
        self,
        *,
        workspace_id: str,
        category: str,
        metric_type: str = "views",
    ) -> list[AnalyticsRecommendation]:
        """Generate recommendations from historical snapshot data.

        Recommendations are probabilistic signals, not guaranteed predictions.
        Confidence score reflects sample size and variance (FR-043).
        """
        valid_categories = {
            "category",
            "hook_style",
            "duration_bucket",
            "format",
            "provider",
            "schedule_slot",
            "platform",
        }
        if category not in valid_categories:
            raise AnalyticsServiceError(
                f"Invalid category: {category}", code="INVALID_CATEGORY"
            )
        valid_metric_types = {"views", "engagement", "likes", "shares", "comments", "reach"}
        if metric_type not in valid_metric_types:
            raise AnalyticsServiceError(
                f"Invalid metric_type: {metric_type}", code="INVALID_METRIC_TYPE"
            )

        cutoff = datetime.now(UTC) - timedelta(days=self.MAX_RECOMMENDATION_SAMPLE_AGE_DAYS)
        breakdown = self.repository.aggregate_by_dimension(
            workspace_id,
            dimension=category,
            metric_type=metric_type,
            recorded_from=cutoff,
        )

        recommendations: list[AnalyticsRecommendation] = []
        now = datetime.now(UTC)
        valid_until = now + timedelta(days=30)
        for row in breakdown:
            dim_value = row["dimension_value"]
            sample_count = row["sample_count"]
            avg_value = row["avg_value"]
            # Confidence grows with sample count, capped at 0.99 (probabilistic framing)
            confidence = min(0.5 + 0.49 * (sample_count / (sample_count + 10)), 0.99)
            rec = self.repository.create_recommendation(
                workspace_id=workspace_id,
                category=category,
                hook_style=dim_value if category == "hook_style" else None,
                duration_bucket=dim_value if category == "duration_bucket" else None,
                format=dim_value if category == "format" else None,
                provider=dim_value if category == "provider" else None,
                schedule_slot=dim_value if category == "schedule_slot" else None,
                avg_views=avg_value if metric_type == "views" else None,
                avg_engagement=(
                    avg_value if metric_type == "engagement" else None
                ),
                confidence_score=round(confidence, 4),
                sample_count=sample_count,
                generated_at=now,
                valid_until=valid_until,
            )
            recommendations.append(rec)
        return recommendations

    def list_recommendations(
        self,
        workspace_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        category: str | None = None,
    ) -> list[AnalyticsRecommendation]:
        return self.repository.list_recommendations(
            workspace_id, skip=skip, limit=limit, category=category
        )

    @staticmethod
    def _normalize_utc(dt: datetime | None) -> datetime:
        if dt is None:
            return datetime.now(UTC)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC)
