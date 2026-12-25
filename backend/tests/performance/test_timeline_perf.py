"""Performance benchmarks for CLIP-009 Integration Polish slice.

Covers timeline render, seek operation, and autosave timing using the
CLIP-STUDIO-001 Drafts API conventions established in
``backend/tests/integration/test_render_api.py``.
"""

import time
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from fastapi import FastAPI

from app.api.dependencies import get_current_principal, get_current_workspace_id, get_db_session
from app.db.session import get_db
from app.db.base import Base
from app.db.models import Draft, TimelineTrack, TimelineClip
from app.repositories.draft_repository import DraftRepository
from app.api.v1.endpoints import drafts
from app.services.auth import AuthPrincipal

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

TEST_DATABASE_URL_ASYNC = "sqlite+aiosqlite:///:memory:"
TEST_DATABASE_URL_SYNC = "sqlite:///:memory:"

WORKSPACE_ID = "00000000-0000-0000-0000-000000000001"
USER_ID = "00000000-0000-0000-0000-000000000002"

# Performance thresholds (seconds)
TIMELINE_RENDER_THRESHOLD = 2.0
SEEK_OPERATION_THRESHOLD = 0.1
AUTOSAVE_THRESHOLD = 1.0


def make_test_app(db_session: AsyncSession) -> FastAPI:
    """Build a FastAPI app with the drafts router and test dependency overrides."""
    test_app = FastAPI()
    test_app.include_router(drafts.router, prefix="/api/v1")

    async def override_get_db():
        yield db_session

    def override_get_db_session():
        sync_engine = create_engine(
            TEST_DATABASE_URL_SYNC,
            echo=False,
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(sync_engine)
        sync_factory = sessionmaker(
            bind=sync_engine,
            class_=Session,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
        return sync_factory

    def override_get_current_workspace_id():
        return WORKSPACE_ID

    def override_get_current_principal():
        return AuthPrincipal(
            user_id=USER_ID,
            workspace_id=WORKSPACE_ID,
        )

    test_app.dependency_overrides[get_db] = override_get_db
    test_app.dependency_overrides[get_db_session] = override_get_db_session
    test_app.dependency_overrides[get_current_workspace_id] = override_get_current_workspace_id
    test_app.dependency_overrides[get_current_principal] = override_get_current_principal

    return test_app


@pytest.mark.asyncio
class TestTimelinePerformance:
    """Performance benchmarks for timeline-related operations (CLIP-009)."""

    async def _seed_draft_with_timeline(
        self,
        db_session: AsyncSession,
        clip_count: int = 100,
        tracks_per_clip: int = 1,
    ) -> str:
        """Seed a draft with timeline tracks and clips directly in the DB.

        Returns the draft id.
        """
        draft = Draft(
            id=str(uuid4()),
            workspace_id=WORKSPACE_ID,
            title="Perf Draft",
            status="editing",
            version=1,
            source_video_id="00000000-0000-0000-0000-000000000099",
            timeline={"tracks": []},
            source_map=None,
            metadata={},
        )
        db_session.add(draft)
        await db_session.flush()
        await db_session.refresh(draft)

        repo = DraftRepository(db_session)

        clip_duration_ms = 5000
        gap_ms = 100
        for i in range(clip_count):
            # Each clip gets its own track with a unique track_index to satisfy
            # the (draft_id, track_index) unique constraint.
            track_index = i
            track = await repo.create_track(
                draft_id=draft.id,
                track_index=track_index,
                track_type="video",
                name=f"Track {track_index}",
            )
            start_time = i * (clip_duration_ms + gap_ms)
            await repo.create_clip(
                track_id=track.id,
                clip_type="video",
                source_ref_id="00000000-0000-0000-0000-000000000088",
                source_ref_type="source_record",
                start_time=start_time,
                end_time=start_time + clip_duration_ms,
                source_start=0,
                source_end=clip_duration_ms,
                properties={"opacity": 1.0, "scale": 1.0},
                metadata={"index": i},
            )

        await db_session.commit()
        return draft.id

    async def test_timeline_render_with_100_clips(self, db_session: AsyncSession):
        """GET timeline endpoint with 100 clips must respond under threshold."""
        draft_id = await self._seed_draft_with_timeline(db_session, clip_count=100)

        app = make_test_app(db_session)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            start = time.perf_counter()
            response = await client.get(f"/api/v1/drafts/{draft_id}/timeline")
            elapsed = time.perf_counter() - start

        assert response.status_code == 200, response.text
        data = response.json()
        assert data["total_duration_ms"] > 0
        assert len(data["tracks"]) > 0

        total_clips = sum(len(t.get("clips", [])) for t in data["tracks"])
        assert total_clips == 100

        assert elapsed < TIMELINE_RENDER_THRESHOLD, (
            f"Timeline render took {elapsed:.3f}s, threshold is {TIMELINE_RENDER_THRESHOLD}s"
        )

    async def test_seek_operation_timing(self, db_session: AsyncSession):
        """Simulate seeking to various timeline positions and measure time."""
        draft_id = await self._seed_draft_with_timeline(db_session, clip_count=100)

        app = make_test_app(db_session)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Fetch the timeline once to get clip boundaries.
            resp = await client.get(f"/api/v1/drafts/{draft_id}/timeline")
            assert resp.status_code == 200
            timeline = resp.json()

            # Collect all clip [start, end) intervals across tracks.
            intervals = []
            for track in timeline["tracks"]:
                for clip in track.get("clips", []):
                    intervals.append((clip["start_time"], clip["end_time"]))
            intervals.sort()

            total_duration = timeline["total_duration_ms"]

            # Seek positions spread across the timeline.
            seek_positions = [
                int(total_duration * frac) for frac in (0.0, 0.25, 0.5, 0.75, 1.0)
            ]

            start = time.perf_counter()
            for pos in seek_positions:
                # Simulate a seek: find the clip that contains the seek position.
                containing = None
                for s, e in intervals:
                    if s <= pos < e:
                        containing = (s, e)
                        break
                # If no clip contains the position, find the nearest upcoming clip.
                if containing is None:
                    upcoming = [(s, e) for s, e in intervals if s >= pos]
                    if upcoming:
                        containing = upcoming[0]
            elapsed = time.perf_counter() - start

        assert elapsed < SEEK_OPERATION_THRESHOLD, (
            f"Seek simulation took {elapsed:.3f}s, threshold is {SEEK_OPERATION_THRESHOLD}s"
        )

    async def test_autosave_timing(self, db_session: AsyncSession):
        """POST autosave endpoint must respond under threshold."""
        draft_id = await self._seed_draft_with_timeline(db_session, clip_count=10)

        app = make_test_app(db_session)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            payload = {
                "timeline": {
                    "tracks": [
                        {
                            "track_index": 0,
                            "track_type": "video",
                            "name": "Autosave Track",
                            "clips": [],
                        }
                    ],
                },
                "source_map": None,
                "metadata": {"autosaved": True},
                "version": 1,
            }

            start = time.perf_counter()
            response = await client.post(
                f"/api/v1/drafts/{draft_id}/autosave",
                json=payload,
            )
            elapsed = time.perf_counter() - start

        assert response.status_code == 200, response.text
        data = response.json()
        assert data["success"] is True

        assert elapsed < AUTOSAVE_THRESHOLD, (
            f"Autosave took {elapsed:.3f}s, threshold is {AUTOSAVE_THRESHOLD}s"
        )
