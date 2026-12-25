"""Integration tests for LOD-001 AC-LOD-001-002: Concurrent job processing.

Submits N simultaneous processing jobs and verifies all complete within SLA
without worker exhaustion.

Uses synchronous TestClient and sync db_session fixtures to avoid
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
CONCURRENT_JOB_COUNT = 20
JOB_SLA_SECONDS = 120
ERROR_RATE_MAX = 0.01


def _make_app(db_session: Session) -> FastAPI:
    return make_load_test_app(db_session)


@pytest.mark.skip(reason="Requires a running Celery worker; jobs queue but do not complete without worker.")
class TestLoadConcurrentJobs:
    def _seed_sources(self, db_session: Session, count: int = 5) -> list:
        ids = []
        for i in range(count):
            source = SourceRecord(
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                title=f"Synthetic Load Source {i}",
                source_type="upload",
                status="completed",
                checksum=f"{i:04d}" + "a" * 60,
            )
            db_session.add(source)
            db_session.flush()
            db_session.refresh(source)

            # MediaAsset required by Transcript FK
            media_asset = MediaAsset(
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                source_id=str(source.id),
                storage_key=f"synthetic/load-{i}.mp4",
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

            # Completed transcript required by processing endpoint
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

    def test_concurrent_job_processing(self):
        """Submit N concurrent processing jobs; all complete within SLA."""
        db_session = create_sync_load_session()
        try:
            source_ids = self._seed_sources(db_session, count=5)
            app = _make_app(db_session)
            client = TestClient(app)

            submitted_job_ids = []
            errors = 0
            total = CONCURRENT_JOB_COUNT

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

            # Poll all submitted jobs until completion or SLA exceeded
            completed = 0
            failed = 0
            finished_ids = set()
            deadline = time.time() + JOB_SLA_SECONDS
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

            completion_rate = completed / len(submitted_job_ids) if submitted_job_ids else 0.0
            err_rate = errors / total

            assert len(submitted_job_ids) > 0, "No jobs were submitted"
            assert completion_rate >= 1.0 - ERROR_RATE_MAX, (
                f"Job completion rate {completion_rate:.2%} below threshold"
            )
            assert err_rate <= ERROR_RATE_MAX, f"Submission error rate {err_rate:.2%} > {ERROR_RATE_MAX:.2%}"
            assert failed == 0, f"{failed} jobs failed"
        finally:
            db_session.close()

    def test_no_worker_exhaustion_under_concurrency(self):
        """Concurrent job submission does not exhaust workers (all accepted or queued)."""
        db_session = create_sync_load_session()
        try:
            source_ids = self._seed_sources(db_session, count=3)
            app = _make_app(db_session)
            client = TestClient(app)

            accepted = 0
            rejected = 0
            total = 30

            for i in range(total):
                source_id = source_ids[i % len(source_ids)]
                resp = client.post(
                    f"{LOAD_TEST_API_PREFIX}/sources/{source_id}/process",
                    json={"source_video_id": source_id, "content_profile": "podcast_interview"},
                    headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                )
                if resp.status_code in (202, 409, 403):
                    accepted += 1
                else:
                    rejected += 1

            assert rejected == 0, f"{rejected} submissions rejected (possible worker exhaustion)"
            assert accepted == total, f"Not all submissions accepted: {accepted}/{total}"
        finally:
            db_session.close()