"""Helpers for ClipYantra load test fixtures and baseline metric assertions (LOD-001).

Provides utilities to create load-test fixtures (sources, jobs, users) and
assert baseline metrics against load test results. All thresholds are draft
baselines and must be validated on representative fixtures.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from typing import Any
from uuid import uuid4

import httpx
from fastapi import FastAPI
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base

def _enable_wal_sync(engine):
    """Enable WAL mode on a sync engine for cross-connection visibility."""
    with engine.connect() as conn:
        conn.execute(text("PRAGMA journal_mode=WAL"))
        conn.commit()


def _make_unique_db_path() -> str:
    """Return a unique temp SQLite database path for each call to avoid
    Windows file-lock conflicts between concurrent test sessions."""
    return os.path.join(
        tempfile.gettempdir(),
        f"clipyantra_load_test_{uuid4().hex}.db",
    )


def create_sync_load_session() -> Session:
    """Create a fresh sync SQLite session for load tests.

    Each call creates a new file-based SQLite database with all tables
    created. Returns a SQLAlchemy sync Session.
    """
    db_path = _make_unique_db_path()
    database_url_sync = f"sqlite:///{db_path}"

    engine = create_engine(
        database_url_sync,
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    _enable_wal_sync(engine)
    Base.metadata.create_all(engine)

    session_factory = sessionmaker(
        bind=engine,
        class_=Session,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )
    session = session_factory()
    return session


def make_load_test_app_from_session(db_session: Session) -> FastAPI:
    """Build a FastAPI app configured for load testing from a sync session.

    Both async (get_db) and sync (get_db_session) DB dependencies share
    the same sync session so sync operations see data committed within
    the test session.
    """
    from tests.load.conftest_load import (
        LOAD_TEST_API_PREFIX,
        LOAD_TEST_USER_ID,
        LOAD_TEST_WORKSPACE_ID,
        make_load_test_app,
    )

    return make_load_test_app(db_session)

# Draft baseline thresholds (mirrors load-tests/k6/thresholds.json)
# These must be validated on representative fixtures before production sign-off.
BASELINE_THRESHOLDS = {
    "health_rps_min": 100,
    "health_p95_latency_ms_max": 200,
    "transcription_p95_latency_ms_max": 2000,
    "publish_p95_latency_ms_max": 2000,
    "metrics_p95_latency_ms_max": 500,
    "error_rate_max": 0.01,
    "concurrent_jobs_completion_rate_min": 1.0,
    "concurrent_jobs_sla_seconds_max": 120,
    "celery_throughput_jobs_per_min_min": 10,
    "celery_queue_depth_max": 50,
    "celery_lost_tasks_max": 0,
    "db_pool_exhaustion_errors_max": 0,
    "ffmpeg_completion_rate_min": 1.0,
    "ffmpeg_oom_events_max": 0,
    "websocket_event_loss_rate_max": 0.01,
}


def p95(latencies_ms: list[float]) -> float:
    """Return the p95 latency from a list of latencies in milliseconds."""
    if not latencies_ms:
        return 0.0
    sorted_lat = sorted(latencies_ms)
    idx = int(round(0.95 * len(sorted_lat))) - 1
    idx = max(0, min(idx, len(sorted_lat) - 1))
    return sorted_lat[idx]


def error_rate(total: int, failed: int) -> float:
    """Return the error rate as a ratio (0.0 to 1.0)."""
    if total == 0:
        return 0.0
    return failed / total


def rps(total_requests: int, duration_seconds: float) -> float:
    """Return requests per second."""
    if duration_seconds <= 0:
        return 0.0
    return total_requests / duration_seconds


def assert_baseline_thresholds(
    *,
    metric_name: str,
    value: float,
    threshold: float,
    direction: str = "max",
) -> None:
    """Assert a measured value against a baseline threshold.

    Args:
        metric_name: Human-readable name of the metric.
        value: Measured value.
        threshold: Threshold value.
        direction: "max" (value must be <= threshold) or "min" (value must be >= threshold).
    """
    if direction == "max":
        assert value <= threshold, (
            f"{metric_name}: {value} exceeds max threshold {threshold}"
        )
    elif direction == "min":
        assert value >= threshold, (
            f"{metric_name}: {value} below min threshold {threshold}"
        )
    else:
        raise ValueError(f"Invalid direction: {direction}")


def assert_error_rate_below_threshold(total: int, failed: int, max_rate: float = 0.01) -> None:
    """Assert error rate is below the given threshold."""
    rate = error_rate(total, failed)
    assert_baseline_thresholds(
        metric_name="error_rate",
        value=rate,
        threshold=max_rate,
        direction="max",
    )


def assert_no_connection_exhaustion(errors: int) -> None:
    """Assert there are zero database connection exhaustion errors."""
    assert_baseline_thresholds(
        metric_name="db_pool_connection_exhaustion_errors",
        value=float(errors),
        threshold=float(BASELINE_THRESHOLDS["db_pool_exhaustion_errors_max"]),
        direction="max",
    )


def assert_no_lost_tasks(lost: int) -> None:
    """Assert there are zero lost Celery tasks."""
    assert_baseline_thresholds(
        metric_name="celery_lost_tasks",
        value=float(lost),
        threshold=float(BASELINE_THRESHOLDS["celery_lost_tasks_max"]),
        direction="max",
    )


def assert_no_oom_events(oom_events: int) -> None:
    """Assert there are zero FFmpeg OOM events."""
    assert_baseline_thresholds(
        metric_name="ffmpeg_oom_events",
        value=float(oom_events),
        threshold=float(BASELINE_THRESHOLDS["ffmpeg_oom_events_max"]),
        direction="max",
    )


async def create_source_via_api(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    payload: dict[str, Any] | None = None,
) -> str:
    """Create a synthetic source via API and return its ID."""
    payload = payload or {
        "filename": "synthetic-load-test.mp4",
        "content_type": "video/mp4",
        "size_bytes": 1024 * 1024 * 10,
        "duration_seconds": 120,
    }
    resp = await client.post(
        f"{LOAD_TEST_API_PREFIX}/sources",
        json=payload,
        headers=headers,
    )
    assert resp.status_code in (200, 201), f"Source creation failed: {resp.status_code} {resp.text}"
    data = resp.json()
    return data["id"]


async def submit_processing_job(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    source_id: str,
) -> str:
    """Submit a processing job and return the job ID."""
    resp = await client.post(
        f"{LOAD_TEST_API_PREFIX}/sources/{source_id}/process",
        json={"source_video_id": source_id, "priority": 0},
        headers=headers,
    )
    assert resp.status_code == 202, f"Job submission failed: {resp.status_code} {resp.text}"
    data = resp.json()
    return data["job_id"]


async def poll_job_status(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    job_id: str,
    timeout_seconds: int = 120,
    poll_interval_seconds: float = 1.0,
) -> str:
    """Poll a job until completion, failure, or timeout. Returns final status."""
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        resp = await client.get(
            f"{LOAD_TEST_API_PREFIX}/jobs/{job_id}",
            headers=headers,
        )
        assert resp.status_code == 200, f"Job status fetch failed: {resp.status_code}"
        status = resp.json().get("status")
        if status in ("completed", "failed"):
            return status
        await asyncio_sleep(poll_interval_seconds)
    return "timeout"




async def asyncio_sleep(seconds: float) -> None:
    """Async sleep helper."""
    await asyncio.sleep(seconds)


async def submit_render_via_api(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    draft_id: str,
    payload: dict[str, Any] | None = None,
) -> str:
    """Submit a render job via API and return the render ID."""
    payload = payload or {"variant": "9:16", "output_dir": "/renders/load-test"}
    resp = await client.post(
        f"{LOAD_TEST_API_PREFIX}/drafts/{draft_id}/render",
        json=payload,
        headers=headers,
    )
    assert resp.status_code == 202, f"Render submission failed: {resp.status_code} {resp.text}"
    data = resp.json()
    return data.get("id") or data.get("render_id")


async def poll_render_status(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    render_id: str,
    timeout_seconds: int = 120,
    poll_interval_seconds: float = 1.0,
) -> str:
    """Poll a render until completion, failure, OOM, or timeout."""
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        resp = await client.get(
            f"{LOAD_TEST_API_PREFIX}/drafts/renders/{render_id}",
            headers=headers,
        )
        assert resp.status_code == 200, f"Render status fetch failed: {resp.status_code}"
        status = resp.json().get("status")
        if status in ("completed", "failed", "oom"):
            return status
        await asyncio_sleep(poll_interval_seconds)
    return "timeout"


def parse_k6_json_results(path: str) -> dict[str, Any]:
    """Parse k6 JSON results output into a dict of metrics."""
    metrics: dict[str, Any] = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            metric_type = entry.get("type", "")
            if metric_type == "Point":
                metric = entry.get("metric", "")
                data = entry.get("data", {})
                value = data.get("value", 0)
                if metric not in metrics:
                    metrics[metric] = []
                metrics[metric].append(value)
            elif metric_type == "Threshold":
                pass  # threshold data not needed for baseline assertions
    return metrics


def assert_k6_thresholds(metrics: dict[str, Any]) -> None:
    """Assert k6 metrics against baseline thresholds."""
    # Health p95 latency
    if "health_latency_ms" in metrics:
        latencies = metrics["health_latency_ms"]
        p95_val = p95(latencies)
        assert_baseline_thresholds(
            metric_name="health_p95_latency_ms",
            value=p95_val,
            threshold=BASELINE_THRESHOLDS["health_p95_latency_ms_max"],
            direction="max",
        )

    # Error rate
    if "errors" in metrics:
        error_values = metrics["errors"]
        if error_values:
            # errors rate is a Ratio metric; last value is the aggregate rate
            rate = error_values[-1]
            assert_baseline_thresholds(
                metric_name="error_rate",
                value=rate,
                threshold=BASELINE_THRESHOLDS["error_rate_max"],
                direction="max",
            )

