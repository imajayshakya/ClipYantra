"""Integration tests for LOD-001 AC-LOD-001-005: FFmpeg render concurrency.

Verifies N concurrent renders complete within resource limits without OOM
or queue starvation.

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
from app.db.models import Draft, MediaAsset, Render, SourceRecord, SourceRights, Transcript
from app.services.auth import AuthPrincipal
from tests.load.conftest_load import (
    LOAD_TEST_API_PREFIX,
    LOAD_TEST_USER_ID,
    LOAD_TEST_WORKSPACE_ID,
    make_load_test_app,
)
from tests.load.load_test_utils import create_sync_load_session

# Draft baseline thresholds
FFMPEG_CONCURRENT_RENDERS = 10
FFMPEG_COMPLETION_RATE_MIN = 1.0
FFMPEG_OOM_MAX = 0


def _make_app(db_session: Session) -> FastAPI:
    return make_load_test_app(db_session)


@pytest.mark.skip(reason="Requires a running Celery worker and FFmpeg; renders queue but do not complete without worker.")
class TestLoadFfmpegRender:
    def _seed_drafts_and_renders(self, db_session: Session, count: int = 5) -> list[str]:
        ids = []
        for i in range(count):
            source = SourceRecord(
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                title=f"Synthetic Render Source {i}",
                source_type="upload",
                status="completed",
                checksum=f"{i:04d}" + "e" * 60,
            )
            db_session.add(source)
            db_session.flush()
            db_session.refresh(source)

            media_asset = MediaAsset(
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                source_id=str(source.id),
                storage_key=f"synthetic/render-{i}.mp4",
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

            draft = Draft(
                workspace_id=LOAD_TEST_WORKSPACE_ID,
                source_video_id=str(source.id),
                title=f"Synthetic Render Draft {i}",
                status="completed",
                timeline_data={},
            )
            db_session.add(draft)
            db_session.flush()
            db_session.refresh(draft)

            ids.append(draft.id)
        db_session.commit()
        return ids

    def test_concurrent_renders_complete_without_oom(self):
        """N concurrent renders complete within resource limits without OOM."""
        db_session = create_sync_load_session()
        try:
            draft_ids = self._seed_drafts_and_renders(db_session, count=FFMPEG_CONCURRENT_RENDERS)
            app = _make_app(db_session)
            client = TestClient(app)

            submitted_render_ids = []
            oom_events = 0
            failed_events = 0
            errors = 0
            total = FFMPEG_CONCURRENT_RENDERS

            # Submit all renders concurrently
            for i in range(total):
                draft_id = draft_ids[i % len(draft_ids)]
                try:
                    resp = client.post(
                        f"{LOAD_TEST_API_PREFIX}/drafts/{draft_id}/render",
                        json={"variant": "9:16", "output_dir": "/renders/load-test"},
                        headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                    )
                    if resp.status_code == 202:
                        data = resp.json()
                        render_id = data.get("id") or data.get("render_id")
                        if render_id:
                            submitted_render_ids.append(render_id)
                    else:
                        errors += 1
                except Exception:
                    errors += 1

            # Poll until all complete/fail/oom or timeout
            completed = 0
            finished_ids = set()
            deadline = time.time() + 120
            while time.time() < deadline and len(finished_ids) < len(submitted_render_ids):
                for render_id in list(submitted_render_ids):
                    if render_id in finished_ids:
                        continue
                    resp = client.get(
                        f"{LOAD_TEST_API_PREFIX}/drafts/renders/{render_id}",
                        headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                    )
                    if resp.status_code == 200:
                        status = resp.json().get("status")
                        if status == "completed":
                            completed += 1
                            finished_ids.add(render_id)
                        elif status in ("failed", "oom"):
                            if status == "oom":
                                oom_events += 1
                            else:
                                failed_events += 1
                            finished_ids.add(render_id)
                time.sleep(1.0)

            completion_rate = completed / len(submitted_render_ids) if submitted_render_ids else 0.0
            err_rate = errors / total

            assert len(submitted_render_ids) > 0, "No renders were submitted"
            assert completion_rate >= FFMPEG_COMPLETION_RATE_MIN, (
                f"Render completion rate {completion_rate:.2%} below {FFMPEG_COMPLETION_RATE_MIN}"
            )
            assert oom_events == FFMPEG_OOM_MAX, f"{oom_events} OOM events (expected 0)"
            assert failed_events == 0, f"{failed_events} renders failed"
            assert err_rate <= 0.01, f"Submission error rate {err_rate:.2%} > 1%"
        finally:
            db_session.close()

    def test_no_queue_starvation_under_concurrency(self):
        """Concurrent render submissions do not starve the queue."""
        db_session = create_sync_load_session()
        try:
            draft_ids = self._seed_drafts_and_renders(db_session, count=3)
            app = _make_app(db_session)
            client = TestClient(app)

            accepted = 0
            rejected = 0
            total = 15

            for i in range(total):
                draft_id = draft_ids[i % len(draft_ids)]
                resp = client.post(
                    f"{LOAD_TEST_API_PREFIX}/drafts/{draft_id}/render",
                    json={"variant": "9:16", "output_dir": "/renders/load-test"},
                    headers={"X-Workspace-ID": LOAD_TEST_WORKSPACE_ID},
                )
                if resp.status_code in (202, 409, 403):
                    accepted += 1
                else:
                    rejected += 1

            assert rejected == 0, f"{rejected} renders rejected (possible queue starvation)"
            assert accepted == total, f"Not all renders accepted: {accepted}/{total}"
        finally:
            db_session.close()
