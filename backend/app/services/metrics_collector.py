"""AN-001 Metrics Collector.

Collects platform metrics from publishing adapters server-side.
Credentials never leave the server; only aggregated metric values are stored.
"""

from datetime import UTC, datetime
from typing import Any


class MetricsCollector:
    """Collects platform metrics from publishing adapters."""

    VALID_PLATFORMS = {"youtube", "instagram", "facebook", "tiktok"}
    VALID_METRIC_TYPES = {"views", "engagement", "likes", "shares", "comments", "reach"}

    def __init__(self, publisher_registry: Any | None = None) -> None:
        self.publisher_registry = publisher_registry

    def collect_platform_metrics(
        self,
        *,
        platform: str,
        external_post_id: str,
        metric_types: set[str] | None = None,
    ) -> dict[str, float]:
        """Collect metrics for a single platform post server-side.

        Returns a dict of metric_type -> metric_value. Raises ValueError for
        invalid platform or metric types so callers can validate inputs.
        """
        if platform not in self.VALID_PLATFORMS:
            raise ValueError(f"Invalid platform: {platform}")
        metric_types = metric_types or self.VALID_METRIC_TYPES
        invalid = metric_types - self.VALID_METRIC_TYPES
        if invalid:
            raise ValueError(f"Invalid metric types: {sorted(invalid)}")

        # Server-side collection from publishing adapters.
        # Credentials are held server-side; only metric values are returned.
        collected: dict[str, float] = {}
        if self.publisher_registry is not None:
            try:
                adapter = self.publisher_registry.get(platform)
            except KeyError:
                adapter = None
            if adapter is not None and hasattr(adapter, "fetch_post_metrics"):
                raw = adapter.fetch_post_metrics(external_post_id)
                for metric_type in metric_types:
                    value = raw.get(metric_type)
                    if isinstance(value, (int, float)):
                        collected[metric_type] = float(value)
        return collected

    def normalize_recorded_at(self, dt: datetime | None = None) -> datetime:
        """Return a UTC timestamp, defaulting to now."""
        if dt is None:
            return datetime.now(UTC)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC)
