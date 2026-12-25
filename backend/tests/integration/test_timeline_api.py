"""Integration tests for Timeline API (CLIP-STUDIO-001)."""

import pytest
from uuid import uuid4
from httpx import AsyncClient


@pytest.mark.asyncio
class TestTimelineTrackOperations:
    """Integration tests for timeline track operations via timeline replacement."""

    async def test_create_tracks_via_timeline_replace(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test creating tracks by replacing timeline."""
        # Create draft
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Track Test",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        # Replace timeline with tracks
        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {
                        "track_index": 0,
                        "track_type": "video",
                        "name": "Main Video",
                        "is_enabled": True,
                        "is_locked": False,
                        "volume": 1.0,
                        "clips": [],
                    },
                    {
                        "track_index": 1,
                        "track_type": "audio",
                        "name": "Audio Track",
                        "is_enabled": True,
                        "is_locked": False,
                        "volume": 0.8,
                        "clips": [],
                    },
                    {
                        "track_index": 2,
                        "track_type": "captions",
                        "name": "Captions",
                        "clips": [],
                    },
                ],
            },
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["tracks"]) == 3

        # Verify track properties
        video_track = next(t for t in data["tracks"] if t["track_type"] == "video")
        assert video_track["name"] == "Main Video"
        assert video_track["track_index"] == 0
        assert video_track["is_enabled"] is True

        audio_track = next(t for t in data["tracks"] if t["track_type"] == "audio")
        assert audio_track["volume"] == 0.8

    async def test_reorder_tracks_via_timeline_replace(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test reordering tracks by replacing timeline."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Reorder Test",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        # Initial timeline
        await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {"track_index": 0, "track_type": "video", "name": "Video"},
                    {"track_index": 1, "track_type": "audio", "name": "Audio"},
                    {"track_index": 2, "track_type": "captions", "name": "Captions"},
                ],
            },
            headers=auth_headers,
        )

        # Reorder: captions, video, audio
        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {"track_index": 0, "track_type": "captions", "name": "Captions"},
                    {"track_index": 1, "track_type": "video", "name": "Video"},
                    {"track_index": 2, "track_type": "audio", "name": "Audio"},
                ],
            },
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["tracks"][0]["track_type"] == "captions"
        assert data["tracks"][0]["track_index"] == 0
        assert data["tracks"][1]["track_type"] == "video"
        assert data["tracks"][1]["track_index"] == 1
        assert data["tracks"][2]["track_type"] == "audio"
        assert data["tracks"][2]["track_index"] == 2

    async def test_update_track_properties(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test updating track properties (lock, enable, volume)."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Track Props Test",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        # Create timeline
        await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {"track_index": 0, "track_type": "video", "name": "Video", "is_locked": False},
                    {"track_index": 1, "track_type": "audio", "name": "Audio", "volume": 1.0},
                ],
            },
            headers=auth_headers,
        )

        # Update: lock video track, change audio volume
        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {"track_index": 0, "track_type": "video", "name": "Video", "is_locked": True},
                    {"track_index": 1, "track_type": "audio", "name": "Audio", "volume": 0.5},
                ],
            },
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        video_track = next(t for t in data["tracks"] if t["track_type"] == "video")
        audio_track = next(t for t in data["tracks"] if t["track_type"] == "audio")
        assert video_track["is_locked"] is True
        assert audio_track["volume"] == 0.5


@pytest.mark.asyncio
class TestTimelineClipOperations:
    """Integration tests for timeline clip operations via timeline replacement."""

    async def test_create_clips_on_track(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test creating clips on a track."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Clip Test",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        source_id = str(uuid4())
        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {
                        "track_index": 0,
                        "track_type": "video",
                        "clips": [
                            {
                                "clip_type": "video",
                                "source_ref_id": source_id,
                                "source_ref_type": "source_record",
                                "start_time": 0,
                                "end_time": 5000,
                                "source_start": 0,
                                "source_end": 5000,
                            },
                            {
                                "clip_type": "video",
                                "source_ref_id": str(uuid4()),
                                "source_ref_type": "clip_candidate",
                                "start_time": 5000,
                                "end_time": 10000,
                                "source_start": 1000,
                                "source_end": 6000,
                            },
                        ],
                    },
                ],
            },
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["tracks"]) == 1
        assert len(data["tracks"][0]["clips"]) == 2

        # Verify clip properties
        clip1 = data["tracks"][0]["clips"][0]
        assert clip1["clip_type"] == "video"
        assert clip1["source_ref_id"] == source_id
        assert clip1["source_ref_type"] == "source_record"
        assert clip1["start_time"] == 0
        assert clip1["end_time"] == 5000

        clip2 = data["tracks"][0]["clips"][1]
        assert clip2["source_ref_type"] == "clip_candidate"
        assert clip2["source_start"] == 1000
        assert clip2["source_end"] == 6000

    async def test_move_clip_between_tracks(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test moving clip between tracks by replacing timeline."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Move Clip Test",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        # Initial: clip on video track
        await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {
                        "track_index": 0,
                        "track_type": "video",
                        "clips": [
                            {
                                "clip_type": "video",
                                "start_time": 0,
                                "end_time": 3000,
                            },
                        ],
                    },
                    {
                        "track_index": 1,
                        "track_type": "broll",
                        "clips": [],
                    },
                ],
            },
            headers=auth_headers,
        )

        # Move clip to broll track
        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {"track_index": 0, "track_type": "video", "clips": []},
                    {
                        "track_index": 1,
                        "track_type": "broll",
                        "clips": [
                            {
                                "clip_type": "broll",
                                "start_time": 1000,
                                "end_time": 4000,
                            },
                        ],
                    },
                ],
            },
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["tracks"][0]["clips"]) == 0
        assert len(data["tracks"][1]["clips"]) == 1
        assert data["tracks"][1]["clips"][0]["start_time"] == 1000
        assert data["tracks"][1]["clips"][0]["end_time"] == 4000

    async def test_clip_types_all_valid(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test all valid clip types."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "All Clip Types",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {"track_index": 0, "track_type": "video", "clips": [{"clip_type": "video", "start_time": 0, "end_time": 1000}]},
                    {"track_index": 1, "track_type": "audio", "clips": [{"clip_type": "audio", "start_time": 0, "end_time": 1000}]},
                    {"track_index": 2, "track_type": "captions", "clips": [{"clip_type": "caption", "start_time": 0, "end_time": 1000}]},
                    {"track_index": 3, "track_type": "broll", "clips": [{"clip_type": "broll", "start_time": 0, "end_time": 1000}]},
                    {"track_index": 4, "track_type": "effects", "clips": [{"clip_type": "effect", "start_time": 0, "end_time": 1000}]},
                ],
            },
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["tracks"]) == 5

        clip_types = {t["clips"][0]["clip_type"] for t in data["tracks"]}
        assert clip_types == {"video", "audio", "caption", "broll", "effect"}

    async def test_clip_without_source_ref(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test clip without source reference (e.g., generated effect)."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "No Source Ref",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {
                        "track_index": 0,
                        "track_type": "effects",
                        "clips": [
                            {
                                "clip_type": "effect",
                                "source_ref_id": None,
                                "source_ref_type": None,
                                "start_time": 0,
                                "end_time": 2000,
                                "properties": {"effect_type": "blur", "intensity": 0.7},
                            },
                        ],
                    },
                ],
            },
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        clip = data["tracks"][0]["clips"][0]
        assert clip["source_ref_id"] is None
        assert clip["source_ref_type"] is None
        assert clip["properties"] == {"effect_type": "blur", "intensity": 0.7}

    async def test_total_duration_calculation(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test total_duration_ms is calculated correctly."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Duration Test",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {
                        "track_index": 0,
                        "track_type": "video",
                        "clips": [
                            {"clip_type": "video", "start_time": 0, "end_time": 5000},
                            {"clip_type": "video", "start_time": 5000, "end_time": 10000},
                        ],
                    },
                    {
                        "track_index": 1,
                        "track_type": "audio",
                        "clips": [
                            {"clip_type": "audio", "start_time": 0, "end_time": 8000},
                        ],
                    },
                ],
            },
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        # Max end_time across all clips is 10000
        assert data["total_duration_ms"] == 10000


@pytest.mark.asyncio
class TestTimelineValidation:
    """Integration tests for timeline validation."""

    async def test_invalid_track_type_rejected(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test that invalid track type is rejected."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Invalid Track Type",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {"track_index": 0, "track_type": "invalid_type", "clips": []},
                ],
            },
            headers=auth_headers,
        )

        # Should fail with 422 or 500 (check constraint)
        assert response.status_code in (422, 500)

    async def test_invalid_clip_type_rejected(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test that invalid clip type is rejected."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Invalid Clip Type",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {
                        "track_index": 0,
                        "track_type": "video",
                        "clips": [
                            {"clip_type": "invalid_type", "start_time": 0, "end_time": 1000},
                        ],
                    },
                ],
            },
            headers=auth_headers,
        )

        # Should fail with 422 or 500 (check constraint)
        assert response.status_code in (422, 500)

    async def test_clip_end_before_start_rejected(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test that clip with end_time < start_time is rejected."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Invalid Clip Duration",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {
                        "track_index": 0,
                        "track_type": "video",
                        "clips": [
                            {"clip_type": "video", "start_time": 5000, "end_time": 3000},
                        ],
                    },
                ],
            },
            headers=auth_headers,
        )

        # Should fail with 422 or 500 (check constraint)
        assert response.status_code in (422, 500)

    async def test_volume_out_of_bounds_rejected(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test that volume > 2.0 or < 0.0 is rejected."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Invalid Volume",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        response = await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {"track_index": 0, "track_type": "audio", "volume": 2.5, "clips": []},
                ],
            },
            headers=auth_headers,
        )

        # Should fail with 422 or 500 (check constraint)
        assert response.status_code in (422, 500)


@pytest.mark.asyncio
class TestTimelineRead:
    """Integration tests for reading timeline."""

    async def test_get_timeline_returns_tracks_and_clips(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test GET /timeline returns complete track and clip data."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Read Timeline Test",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        # Create timeline
        await async_client.put(
            f"/api/v1/drafts/{draft['id']}/timeline",
            json={
                "tracks": [
                    {
                        "track_index": 0,
                        "track_type": "video",
                        "name": "Video",
                        "clips": [
                            {
                                "clip_type": "video",
                                "source_ref_id": str(uuid4()),
                                "source_ref_type": "source_record",
                                "start_time": 0,
                                "end_time": 3000,
                                "source_start": 0,
                                "source_end": 3000,
                            },
                        ],
                    },
                ],
            },
            headers=auth_headers,
        )

        # Read timeline
        response = await async_client.get(f"/api/v1/drafts/{draft['id']}/timeline", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert len(data["tracks"]) == 1
        assert data["tracks"][0]["track_type"] == "video"
        assert data["tracks"][0]["name"] == "Video"
        assert len(data["tracks"][0]["clips"]) == 1
        assert data["tracks"][0]["clips"][0]["start_time"] == 0
        assert data["tracks"][0]["clips"][0]["end_time"] == 3000
        assert data["total_duration_ms"] == 3000

    async def test_get_empty_timeline(self, async_client: AsyncClient, auth_headers: dict, workspace_id: str, source_video_id: str):
        """Test GET /timeline for draft with no tracks."""
        create_resp = await async_client.post(
            "/api/v1/drafts",
            json={
                "workspace_id": workspace_id,
                "source_video_id": source_video_id,
                "title": "Empty Timeline",
            },
            headers=auth_headers,
        )
        draft = create_resp.json()

        response = await async_client.get(f"/api/v1/drafts/{draft['id']}/timeline", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["tracks"] == []
        assert data["total_duration_ms"] == 0