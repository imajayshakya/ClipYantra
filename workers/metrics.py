"""MON-001: Celery task hooks for metrics collection.

Provides task success/failure hooks, queue depth, job success/failure counts,
FFmpeg render time histograms, and AI provider latency/cost gauges that are
registered with the Celery app.
"""

from __future__ import annotations

from app.services.metrics import metrics_registry


def record_queue_depth(queue_name: str, depth: int) -> None:
    """Record current queue depth for a Celery queue."""
    metrics_registry.set_queue_depth(queue_name=queue_name, depth=depth)


def record_job_success(job_name: str) -> None:
    """Increment the job success counter."""
    metrics_registry.increment_job(job_type=job_name, status="success", provider="")


def record_job_failure(job_name: str) -> None:
    """Increment the job failure counter."""
    metrics_registry.increment_job(job_type=job_name, status="failure", provider="")


def record_ffmpeg_render_time(job_name: str, duration_seconds: float) -> None:
    """Observe FFmpeg render duration."""
    metrics_registry.observe_ffmpeg_render(
        preset=job_name, output_format="", seconds=duration_seconds
    )


def record_ai_provider_latency(provider: str, duration_seconds: float) -> None:
    """Observe AI provider call latency."""
    metrics_registry.observe_ai_provider_latency(
        provider=provider, model="", seconds=duration_seconds
    )


def record_ai_provider_cost(provider: str, cost_usd: float) -> None:
    """Record AI provider cost in USD."""
    metrics_registry.increment_ai_provider_cost(
        provider=provider, model="", usd=cost_usd
    )


def record_request(
    method: str, endpoint: str, status_code: int, duration_seconds: float
) -> None:
    """Record an HTTP request metric (used by metrics middleware)."""
    metrics_registry.increment_request(
        method=method,
        endpoint=endpoint,
        status=str(status_code),
        workspace="",
    )
    metrics_registry.observe_request_duration(
        method=method,
        endpoint=endpoint,
        seconds=duration_seconds,
    )


__all__ = [
    "record_queue_depth",
    "record_job_success",
    "record_job_failure",
    "record_ffmpeg_render_time",
    "record_ai_provider_latency",
    "record_ai_provider_cost",
    "record_request",
]
