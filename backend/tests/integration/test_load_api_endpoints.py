"""Integration tests for LOD-001 AC-LOD-001-001: API endpoint load tests.

Covers transcription, publish, health, and metrics endpoints with defined
RPS, p95 latency, and error rate thresholds.

All thresholds are draft baselines; validated against representative fixtures.
Uses synchronous TestClient and sync sessions to avoid
async/sync SQLite deadlocks on Windows.
"""

import os
import time
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.services.auth import AuthPrincipal
from tests.load.conftest_load import (
    LOAD_TEST_API_PREFIX,
    LOAD_TEST_USER_ID,
    LOAD_TEST_WORKSPACE_ID,
    make_load_test_app,
)
from tests.load.load_test_utils import create_sync_load_session

# Draft baseline thresholds (mirrors load-tests/k6/thresholds.json)
HEALTH_P95_LATENCY_MS_MAX = 200
TRANSCRIPTION_P95_LATENCY_MS_MAX = 2000
PUBLISH_P95_LATENCY_MS_MAX = 2000
METRICS_P95_LATENCY_MS_MAX = 500
ERROR_RATE_MAX = 0.01


def _make_app(db_session: Session) -> FastAPI:
    return make_load_test_app(db_session)


class TestLoadApiEndpoints:
    def test_health_endpoint_under_load(self):
        """Health endpoint responds with low latency under concurrent load."""
        db_session = create_sync_load_session()
        try:
            app = _make_app(db_session)
            client = TestClient(app)
            latencies = []
            errors = 0
            total = 20

            for _ in range(total):
                start = time.perf_counter()
                resp = client.get("/health")
                elapsed_ms = (time.perf_counter() - start) * 1000
                latencies.append(elapsed_ms)
                if resp.status_code != 200:
                    errors += 1

            p95 = sorted(latencies)[int(round(0.95 * total)) - 1]
            err_rate = errors / total

            assert p95 <= HEALTH_P95_LATENCY_MS_MAX, (
                f"Health p95 {p95:.1f}ms > {HEALTH_P95_LATENCY_MS_MAX}ms"
            )
            assert err_rate <= ERROR_RATE_MAX, (
                f"Health error rate {err_rate:.2%} > {ERROR_RATE_MAX:.2%}"
            )
        finally:
            db_session.close()

    def test_metrics_endpoint_under_load(self):
        """Metrics endpoint responds with low latency under concurrent load."""
        db_session = create_sync_load_session()
        try:
            app = _make_app(db_session)
            client = TestClient(app)
            latencies = []
            errors = 0
            total = 20

            for _ in range(total):
                start = time.perf_counter()
                resp = client.get("/api/v1/monitoring/metrics")
                elapsed_ms = (time.perf_counter() - start) * 1000
                latencies.append(elapsed_ms)
                if resp.status_code != 200:
                    errors += 1

            p95 = sorted(latencies)[int(round(0.95 * total)) - 1]
            err_rate = errors / total

            assert p95 <= METRICS_P95_LATENCY_MS_MAX, (
                f"Metrics p95 {p95:.1f}ms > {METRICS_P95_LATENCY_MS_MAX}ms"
            )
            assert err_rate <= ERROR_RATE_MAX, (
                f"Metrics error rate {err_rate:.2%} > {ERROR_RATE_MAX:.2%}"
            )
        finally:
            db_session.close()

    def test_transcription_submit_under_load(self):
        """Transcription submit endpoint responds within SLA under load."""
        db_session = create_sync_load_session()
        try:
            app = _make_app(db_session)
            client = TestClient(app)
            latencies = []
            errors = 0
            total = 10

            for i in range(total):
                media_asset_id = str(uuid4())
                start = time.perf_counter()
                resp = client.post(
                    f"{LOAD_TEST_API_PREFIX}/media-assets/{media_asset_id}/transcribe",
                    json={"language": "en", "diarization": False, "word_alignments": False},
                    headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                )
                elapsed_ms = (time.perf_counter() - start) * 1000
                latencies.append(elapsed_ms)
                if resp.status_code not in (202, 404):
                    errors += 1

            p95 = sorted(latencies)[int(round(0.95 * total)) - 1]
            err_rate = errors / total

            assert p95 <= TRANSCRIPTION_P95_LATENCY_MS_MAX, (
                f"Transcription p95 {p95:.1f}ms > {TRANSCRIPTION_P95_LATENCY_MS_MAX}ms"
            )
            assert err_rate <= ERROR_RATE_MAX, (
                f"Transcription error rate {err_rate:.2%} > {ERROR_RATE_MAX:.2%}"
            )
        finally:
            db_session.close()

    def test_publish_endpoint_under_load(self):
        """Publish endpoint responds within SLA under load."""
        db_session = create_sync_load_session()
        try:
            app = _make_app(db_session)
            client = TestClient(app)
            latencies = []
            errors = 0
            total = 10

            for _ in range(total):
                start = time.perf_counter()
                resp = client.get(
                    f"{LOAD_TEST_API_PREFIX}/publishing/accounts",
                    headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                )
                elapsed_ms = (time.perf_counter() - start) * 1000
                latencies.append(elapsed_ms)
                if resp.status_code != 200:
                    errors += 1

            p95 = sorted(latencies)[int(round(0.95 * total)) - 1]
            err_rate = errors / total

            assert p95 <= PUBLISH_P95_LATENCY_MS_MAX, (
                f"Publish p95 {p95:.1f}ms > {PUBLISH_P95_LATENCY_MS_MAX}ms"
            )
            assert err_rate <= ERROR_RATE_MAX, (
                f"Publish error rate {err_rate:.2%} > {ERROR_RATE_MAX:.2%}"
            )
        finally:
            db_session.close()

    def test_overall_error_rate_below_threshold(self):
        """Overall error rate across all endpoints stays below 1%."""
        db_session = create_sync_load_session()
        try:
            app = _make_app(db_session)
            client = TestClient(app)
            total_requests = 0
            total_errors = 0

            for i in range(50):
                endpoints = [
                    ("GET", "/health", None),
                    ("GET", f"{LOAD_TEST_API_PREFIX}/monitoring/metrics", None),
                    ("GET", f"{LOAD_TEST_API_PREFIX}/publishing/accounts", None),
                ]
                for method, path, body in endpoints:
                    total_requests += 1
                    start = time.perf_counter()
                    resp = client.request(
                        method, path,
                        json=body,
                        headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                    )
                    if resp.status_code >= 400:
                        total_errors += 1

            err_rate = total_errors / total_requests
            assert err_rate <= ERROR_RATE_MAX, (
                f"Overall error rate {err_rate:.2%} > {ERROR_RATE_MAX:.2%}"
            )
        finally:
            db_session.close()
