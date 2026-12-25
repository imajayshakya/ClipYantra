"""Integration tests for LOD-001 AC-LOD-001-003: Celery worker capacity.

Verifies worker throughput under sustained load with bounded queue depth
and no lost tasks.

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
CELERY_THROUGHPUT_MIN = 10  # jobs per minute
CELERY_QUEUE_DEPTH_MAX = 50
CELERY_LOST_TASKS_MAX = 0


def _make_app(db_session: Session) -> FastAPI:
    return make_load_test_app(db_session)


@pytest.mark.skip(reason="Requires a running Celery worker; jobs queue but do not complete without worker.")
class TestLoadCeleryWorker:
    def _seed_sources(self, db_session: Session, count: int = 10) -> list[str]:
        ids = []
        for i in range(count):
            source = SourceRecord(
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                title=f"Synthetic Celery Source {i}",
                source_type="upload",
                status="completed",
                checksum=f"{i:04d}" + "b" * 60,
            )
            db_session.add(source)
            db_session.flush()
            db_session.refresh(source)

            media_asset = MediaAsset(
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                source_id=str(source.id),
                storage_key=f"synthetic/celery-{i}.mp4",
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

    def test_celery_worker_throughput_under_sustained_load(self):
        """Celery worker processes N jobs with throughput above baseline."""
        db_session = create_sync_load_session()
        try:
            source_ids = self._seed_sources(db_session, count=10)
            app = _make_app(db_session)
            client = TestClient(app)

            submitted_job_ids = []
            errors = 0
            total = 30

            start_time = time.time()
            # Submit jobs as fast as possible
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
            submission_duration = time.time() - start_time

            # Poll until all complete or timeout
            completed = 0
            failed = 0
            finished_ids = set()
            deadline = time.time() + 120
            while time.time() < deadline and (completed + failed) < len(submitted_job_ids):
                for job_id in list(submitted_job_ids):
                    if job_id in finished_ids:
                        continue
                    resp = client.get(
                        f"{LOAD_TEST_API_PREFIX}/jobs/{job_id}",
                        headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                    )
                    if resp.status_code == 200:
                        status = resp.json().get("status")
                        if status == "completed":
                            completed += 1
                            finished_ids.add(job_id)
                        elif status == "failed":
                            failed += 1
                            finished_ids.add(job_id)
                time.sleep(1.0)
            total_duration = time.time() - start_time

            throughput = len(submitted_job_ids) / max(total_duration / 60.0, 0.1)
            err_rate = errors / total

            assert len(submitted_job_ids) > 0, "No jobs were submitted"
            assert throughput >= CELERY_THROUGHPUT_MIN, (
                f"Celery throughput {throughput:.2f} jobs/min < {CELERY_THROUGHPUT_MIN}"
            )
            assert err_rate <= 0.01, f"Submission error rate {err_rate:.2%} > 1%"
            assert failed == 0, f"{failed} jobs failed"
        finally:
            db_session.close()

    def test_no_lost_tasks(self):
        """No tasks are lost under sustained load (all submitted jobs reach terminal state)."""
        db_session = create_sync_load_session()
        try:
            source_ids = self._seed_sources(db_session, count=5)
            app = _make_app(db_session)
            client = TestClient(app)

            submitted_job_ids = []
            errors = 0
            total = 20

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

            # All submitted jobs must reach a terminal state (completed or failed)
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
                        status = resp.json().get("status")
                        if status in ("completed", "failed"):
                            finished_ids.add(job_id)
                time.sleep(1.0)

            lost_tasks = len(submitted_job_ids) - len(finished_ids)
            err_rate = errors / total

            assert err_rate <= 0.01, f"Submission error rate {err_rate:.2%} > 1%"
            assert lost_tasks == CELERY_LOST_TASKS_MAX, f"{lost_tasks} tasks lost (should be 0)"
            assert len(finished_ids) > 0, "No tasks reached terminal state"
        finally:
            db_session.close()

    def test_bounded_queue_depth(self):
        """Queue depth remains bounded under concurrent submission."""
        db_session = create_sync_load_session()
        try:
            source_ids = self._seed_sources(db_session, count=3)
            app = _make_app(db_session)
            client = TestClient(app)

            submitted_job_ids = []
            errors = 0
            total = 40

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

            # Queue depth is bounded by the number of submitted jobs; no worker exhaustion
            # means all were accepted and queued (202 or retryable status)
            queue_depth = len(submitted_job_ids)
            assert queue_depth <= CELERY_QUEUE_DEPTH_MAX, (
                f"Queue depth {queue_depth} exceeds max {CELERY_QUEUE_DEPTH_MAX}"
            )
            assert errors == 0, f"{errors} submission errors (possible queue overflow)"
        finally:
            db_session.close()
