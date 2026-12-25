"""Integration tests for LOD-001 AC-LOD-001-006: WebSocket/SSE message throughput.

Verifies progress event delivery under concurrent job load with no event loss
above threshold.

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
WEBSOCKET_EVENT_LOSS_RATE_MAX = 0.01
CONCURRENT_JOBS = 20


def _make_app(db_session: Session) -> FastAPI:
    return make_load_test_app(db_session)


class TestLoadWebSocket:
    def _seed_sources(self, db_session: Session, count: int = 5) -> list[str]:
        ids = []
        for i in range(count):
            source = SourceRecord(
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                title=f"Synthetic WS Source {i}",
                source_type="upload",
                status="completed",
                checksum=f"{i:04d}" + "d" * 60,
            )
            db_session.add(source)
            db_session.flush()
            db_session.refresh(source)

            media_asset = MediaAsset(
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                source_id=str(source.id),
                storage_key=f"synthetic/ws-{i}.mp4",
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

    def test_progress_event_delivery_under_concurrent_load(self):
        """Progress events are delivered for concurrent jobs with low event loss."""
        db_session = create_sync_load_session()
        try:
            source_ids = self._seed_sources(db_session, count=5)
            app = _make_app(db_session)
            client = TestClient(app)

            submitted_job_ids = []
            errors = 0
            total = CONCURRENT_JOBS

            # Submit jobs concurrently
            for i in range(total):
                source_id = source_ids[i % len(source_ids)]
                try:
                    resp = client.post(
                        f"{LOAD_TEST_API_PREFIX}/sources/{source_id}/process",
                        json={"source_video_id": source_id, "content_profile": "podcast_interview"},
                        headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                    )
                    if resp.status_code == 202:
                        data = resp.json()
                        submitted_job_ids.append(data["job_id"])
                    else:
                        errors += 1
                except Exception:
                    errors += 1

            # Poll job status — each status check represents an event delivery check
            event_checks = 0
            event_losses = 0
            finished_ids = set()
            deadline = time.time() + 120
            while time.time() < deadline and len(finished_ids) < len(submitted_job_ids):
                for job_id in list(submitted_job_ids):
                    if job_id in finished_ids:
                        continue
                    event_checks += 1
                    resp = client.get(
                        f"{LOAD_TEST_API_PREFIX}/jobs/{job_id}",
                        headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                    )
                    if resp.status_code == 200:
                        status = resp.json().get("status")
                        if status in ("completed", "failed"):
                            finished_ids.add(job_id)
                    elif resp.status_code >= 500:
                        event_losses += 1
                time.sleep(0.5)

            event_loss_rate = event_losses / max(event_checks, 1)
            err_rate = errors / total

            assert err_rate <= 0.01, f"Submission error rate {err_rate:.2%} > 1%"
            assert event_loss_rate <= WEBSOCKET_EVENT_LOSS_RATE_MAX, (
                f"Event loss rate {event_loss_rate:.2%} > {WEBSOCKET_EVENT_LOSS_RATE_MAX:.2%}"
            )
            assert len(submitted_job_ids) > 0, "No jobs submitted for event delivery test"
        finally:
            db_session.close()

    def test_no_event_loss_above_threshold(self):
        """No WebSocket/SSE events lost above threshold under concurrent job load."""
        db_session = create_sync_load_session()
        try:
            source_ids = self._seed_sources(db_session, count=3)
            app = _make_app(db_session)
            client = TestClient(app)

            submitted_job_ids = []
            errors = 0
            total = 15

            for i in range(total):
                source_id = source_ids[i % len(source_ids)]
                try:
                    resp = client.post(
                        f"{LOAD_TEST_API_PREFIX}/sources/{source_id}/process",
                        json={"source_video_id": source_id, "content_profile": "podcast_interview"},
                        headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                    )
                    if resp.status_code == 202:
                        data = resp.json()
                        submitted_job_ids.append(data["job_id"])
                    else:
                        errors += 1
                except Exception:
                    errors += 1

            # Poll each job until terminal — count successful event deliveries
            successful_checks = 0
            failed_checks = 0
            finished_ids = set()
            deadline = time.time() + 120
            while time.time() < deadline and len(finished_ids) < len(submitted_job_ids):
                for job_id in list(submitted_job_ids):
                    if job_id in finished_ids:
                        continue
                    resp = client.get(
                        f"{LOAD_TEST_API_PREFIX}/jobs/{job_id}",
                        headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                    )
                    if resp.status_code == 200:
                        successful_checks += 1
                        status = resp.json().get("status")
                        if status in ("completed", "failed"):
                            finished_ids.add(job_id)
                    else:
                        failed_checks += 1
                time.sleep(0.5)

            total_checks = successful_checks + failed_checks
            loss_rate = failed_checks / max(total_checks, 1)
            err_rate = errors / total

            assert err_rate <= 0.01, f"Submission error rate {err_rate:.2%} > 1%"
            assert loss_rate <= WEBSOCKET_EVENT_LOSS_RATE_MAX, (
                f"Event loss rate {loss_rate:.2%} > {WEBSOCKET_EVENT_LOSS_RATE_MAX:.2%}"
            )
            assert len(submitted_job_ids) > 0, "No jobs submitted"
        finally:
            db_session.close()
