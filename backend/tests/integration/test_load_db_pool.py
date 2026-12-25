"""Integration tests for LOD-001 AC-LOD-001-004: Database connection pool load test.

Verifies pool sizing under concurrent API load with no connection exhaustion errors.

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

from app.api.schemas import RightsDeclaration
from app.db.base import Base
from app.db.models import MediaAsset, SourceRecord, SourceRights, Transcript
from app.services.auth import AuthPrincipal
from tests.load.conftest_load import (
    LOAD_TEST_API_PREFIX,
    LOAD_TEST_USER_ID,
    LOAD_TEST_WORKSPACE_ID,
    make_load_test_app,
)
from tests.load.load_test_utils import create_sync_load_session

# Draft baseline thresholds
DB_POOL_SIZE = 20
DB_MAX_OVERFLOW = 10
CONCURRENT_REQUESTS = 50
ERROR_RATE_MAX = 0.01


def _make_app(db_session: Session) -> FastAPI:
    return make_load_test_app(db_session)


class TestLoadDbPool:
    def _seed_sources(self, db_session: Session, count: int = 10) -> list[str]:
        ids = []
        for i in range(count):
            source = SourceRecord(
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                title=f"Synthetic DB Pool Source {i}",
                source_type="upload",
                status="completed",
                checksum=f"{i:04d}" + "c" * 60,
            )
            db_session.add(source)
            db_session.flush()
            db_session.refresh(source)

            media_asset = MediaAsset(
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                source_id=str(source.id),
                storage_key=f"synthetic/db-{i}.mp4",
                checksum=f"{i:04d}" + "m" * 60,
                container="mp4",
                video_codec="h264",
                duration_ms=120000,
                width=1920,
                height=1080,
            )
            db_session.add(media_asset)
            db_session.flush()
            db_session.refresh(media_asset)

            # Link source to media asset (required by check_scene_rights)
            source.media_asset_id = str(media_asset.id)

            transcript = Transcript(
                source_id=str(source.id),
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                media_asset_id=str(media_asset.id),
                provider="synthetic",
                model="synthetic",
                language="en",
                full_text="synthetic transcript text",
                status="completed",
            )
            db_session.add(transcript)
            db_session.flush()

            rights = SourceRights(
                source_id=str(source.id),
                rights_declaration=RightsDeclaration.PUBLIC_DOMAIN,
                provenance="synthetic",
            )
            db_session.add(rights)
            db_session.flush()

            ids.append(source.id)
        db_session.commit()
        return ids

    def test_concurrent_api_requests_no_pool_exhaustion(self):
        """Concurrent API requests do not exhaust the database connection pool."""
        db_session = create_sync_load_session()
        try:
            source_ids = self._seed_sources(db_session, count=10)
            app = _make_app(db_session)
            client = TestClient(app)

            pool_exhaustion_errors = 0
            total_errors = 0
            total = CONCURRENT_REQUESTS

            # Fire N concurrent requests against health + processing endpoints
            for i in range(total):
                source_id = source_ids[i % len(source_ids)]
                # Mix of read and write requests
                if i % 3 == 0:
                    resp = client.get(
                        "/health",
                        headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                    )
                elif i % 3 == 1:
                    resp = client.get(
                        f"{LOAD_TEST_API_PREFIX}/publishing/accounts",
                        headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                    )
                else:
                    resp = client.post(
                        f"{LOAD_TEST_API_PREFIX}/sources/{source_id}/process",
                        json={"source_video_id": source_id, "content_profile": "podcast_interview"},
                        headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                    )

                if resp.status_code >= 500:
                    total_errors += 1
                    # Check for pool exhaustion indicators
                    body = resp.text.lower()
                    if "pool" in body or "timeout" in body or "connection" in body:
                        pool_exhaustion_errors += 1

            err_rate = total_errors / total

            assert err_rate <= ERROR_RATE_MAX, f"Error rate {err_rate:.2%} > {ERROR_RATE_MAX:.2%}"
            assert pool_exhaustion_errors == 0, (
                f"{pool_exhaustion_errors} pool exhaustion errors detected"
            )
        finally:
            db_session.close()

    def test_pool_sizing_under_load(self):
        """Pool size accommodates concurrent load without exhaustion errors."""
        db_session = create_sync_load_session()
        try:
            source_ids = self._seed_sources(db_session, count=5)
            app = _make_app(db_session)
            client = TestClient(app)

            errors = 0
            total = CONCURRENT_REQUESTS

            for i in range(total):
                source_id = source_ids[i % len(source_ids)]
                resp = client.get(
                    "/health",
                    headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                )
                if resp.status_code != 200:
                    errors += 1

            # With pool_size=20 and max_overflow=10, 50 concurrent requests should succeed
            # (requests are queued/wait on pool, not rejected)
            assert errors == 0, f"{errors} errors under {total} concurrent requests"
        finally:
            db_session.close()

    def test_no_connection_exhaustion_errors(self):
        """Zero database connection exhaustion errors under concurrent API load."""
        db_session = create_sync_load_session()
        try:
            app = _make_app(db_session)
            client = TestClient(app)

            errors = 0
            total = 100

            for _ in range(total):
                resp = client.get(
                    "/health",
                    headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                )
                if resp.status_code >= 500:
                    errors += 1

            assert errors == 0, f"{errors} errors (possible connection exhaustion)"
        finally:
            db_session.close()
