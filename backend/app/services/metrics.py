"""MON-001: Prometheus metrics registry.

Centralized metrics registry for ClipYantra observability. Provides counters,
histograms, and gauges covering HTTP request rate/latency/error rate, Celery
queue depth, job success/failure, AI provider latency/cost, FFmpeg render time,
storage usage, and DB connection pool state.

All metric names are prefixed with ``clipyantra_`` and labels avoid high-cardinality
PII (user IDs, filenames) per the security requirements.
"""

from __future__ import annotations

from typing import Optional

try:  # prometheus_client is optional in lightweight/test environments
    from prometheus_client import Counter, Gauge, Histogram, generate_latest
except ImportError:  # pragma: no cover - fallback for environments without prometheus_client

    class _NoOpMetric:
        """No-op stand-in when prometheus_client is not installed."""

        def labels(self, **_: str) -> "_NoOpMetric":
            return self

        def inc(self, amount: float = 1) -> None:
            return None

        def dec(self, amount: float = 1) -> None:
            return None

        def set(self, value: float) -> None:
            return None

        def observe(self, value: float) -> None:
            return None

        def time(self) -> "_NoOpTimer":
            return _NoOpTimer()

    class _NoOpTimer:
        def __enter__(self) -> "_NoOpTimer":
            return self

        def __exit__(self, *args: object) -> None:
            return None

    def Counter(*_args: object, **_kwargs: object) -> _NoOpMetric:
        return _NoOpMetric()

    def Gauge(*_args: object, **_kwargs: object) -> _NoOpMetric:
        return _NoOpMetric()

    def Histogram(*_args: object, **_kwargs: object) -> _NoOpMetric:
        return _NoOpMetric()

    def generate_latest() -> bytes:
        return b""


# ---------------------------------------------------------------------------
# HTTP request metrics
# ---------------------------------------------------------------------------

HTTP_REQUESTS_TOTAL = Counter(
    "clipyantra_http_requests_total",
    "Total number of HTTP requests",
    ["method", "endpoint", "status", "workspace"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "clipyantra_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
)

ERRORS_TOTAL = Counter(
    "clipyantra_errors_total",
    "Total number of errors",
    ["type", "endpoint", "workspace"],
)

# ---------------------------------------------------------------------------
# Celery / job metrics
# ---------------------------------------------------------------------------

CELERY_QUEUE_DEPTH = Gauge(
    "clipyantra_celery_queue_depth",
    "Current number of pending jobs in a Celery queue",
    ["queue_name"],
)

JOBS_TOTAL = Counter(
    "clipyantra_jobs_total",
    "Total number of jobs by type, status, and provider",
    ["job_type", "status", "provider"],
)

# ---------------------------------------------------------------------------
# AI provider metrics
# ---------------------------------------------------------------------------

AI_PROVIDER_LATENCY_SECONDS = Histogram(
    "clipyantra_ai_provider_latency_seconds",
    "AI provider request latency in seconds",
    ["provider", "model"],
)

AI_PROVIDER_COST_USD = Counter(
    "clipyantra_ai_provider_cost_usd",
    "Total AI provider cost in USD",
    ["provider", "model"],
)

# ---------------------------------------------------------------------------
# FFmpeg render metrics
# ---------------------------------------------------------------------------

FFMPEG_RENDER_DURATION_SECONDS = Histogram(
    "clipyantra_ffmpeg_render_duration_seconds",
    "FFmpeg render duration in seconds",
    ["preset", "output_format"],
)

# ---------------------------------------------------------------------------
# Storage metrics
# ---------------------------------------------------------------------------

STORAGE_USAGE_BYTES = Gauge(
    "clipyantra_storage_usage_bytes",
    "Storage usage in bytes",
    ["storage_type", "bucket"],
)

# ---------------------------------------------------------------------------
# Database connection pool metrics
# ---------------------------------------------------------------------------

DB_POOL_CONNECTIONS = Gauge(
    "clipyantra_db_pool_connections",
    "Database connection pool connections by state",
    ["state"],
)


class MetricsRegistry:
    """Facade over the Prometheus registry for convenience and testing."""

    def increment_request(self, *, method: str, endpoint: str, status: str, workspace: str) -> None:
        """Record an HTTP request."""
        HTTP_REQUESTS_TOTAL.labels(
            method=method, endpoint=endpoint, status=status, workspace=workspace
        ).inc()

    def observe_request_duration(
        self, *, method: str, endpoint: str, seconds: float
    ) -> None:
        """Observe HTTP request latency."""
        HTTP_REQUEST_DURATION_SECONDS.labels(method=method, endpoint=endpoint).observe(
            seconds
        )

    def increment_error(self, *, type: str, endpoint: str, workspace: str) -> None:
        """Record an error."""
        ERRORS_TOTAL.labels(type=type, endpoint=endpoint, workspace=workspace).inc()

    def set_queue_depth(self, *, queue_name: str, depth: int) -> None:
        """Set the current queue depth gauge."""
        CELERY_QUEUE_DEPTH.labels(queue_name=queue_name).set(depth)

    def increment_job(self, *, job_type: str, status: str, provider: str) -> None:
        """Record a job completion."""
        JOBS_TOTAL.labels(job_type=job_type, status=status, provider=provider).inc()

    def observe_ai_provider_latency(
        self, *, provider: str, model: str, seconds: float
    ) -> None:
        """Observe AI provider latency."""
        AI_PROVIDER_LATENCY_SECONDS.labels(provider=provider, model=model).observe(
            seconds
        )

    def increment_ai_provider_cost(self, *, provider: str, model: str, usd: float) -> None:
        """Record AI provider cost."""
        AI_PROVIDER_COST_USD.labels(provider=provider, model=model).inc(usd)

    def observe_ffmpeg_render(
        self, *, preset: str, output_format: str, seconds: float
    ) -> None:
        """Observe FFmpeg render duration."""
        FFMPEG_RENDER_DURATION_SECONDS.labels(
            preset=preset, output_format=output_format
        ).observe(seconds)

    def set_storage_usage(self, *, storage_type: str, bucket: str, bytes: int) -> None:
        """Set storage usage gauge."""
        STORAGE_USAGE_BYTES.labels(storage_type=storage_type, bucket=bucket).set(bytes)

    def set_db_pool_connections(self, *, state: str, count: int) -> None:
        """Set DB connection pool connections gauge."""
        DB_POOL_CONNECTIONS.labels(state=state).set(count)

    def generate_latest(self) -> bytes:
        """Return the latest Prometheus exposition format payload."""
        return generate_latest()


# Module-level singleton used by middleware and workers.
metrics_registry = MetricsRegistry()

__all__ = [
    "HTTP_REQUESTS_TOTAL",
    "HTTP_REQUEST_DURATION_SECONDS",
    "ERRORS_TOTAL",
    "CELERY_QUEUE_DEPTH",
    "JOBS_TOTAL",
    "AI_PROVIDER_LATENCY_SECONDS",
    "AI_PROVIDER_COST_USD",
    "FFMPEG_RENDER_DURATION_SECONDS",
    "STORAGE_USAGE_BYTES",
    "DB_POOL_CONNECTIONS",
    "MetricsRegistry",
    "metrics_registry",
]
