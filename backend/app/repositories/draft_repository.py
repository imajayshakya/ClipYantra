"""CLIP-STUDIO-001: Draft Repository Implementation."""

from abc import ABC
from copy import deepcopy
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.base import BaseModel
from app.db.models import (
    Draft,
    DraftVersion,
    TimelineTrack,
    TimelineClip,
)


class DraftRepositoryBase(ABC):
    """Base interface for draft repository."""

    async def create_draft(self, **kwargs: Any) -> Draft:
        """Create a new draft."""
        raise NotImplementedError

    async def get_draft_by_id(self, draft_id: UUID, *, with_tracks: bool = False, with_versions: bool = False) -> Draft | None:
        """Get draft by ID with optional relationship loading."""
        raise NotImplementedError

    async def get_draft_by_id_with_version(self, draft_id: UUID, expected_version: int) -> Draft | None:
        """Get draft by ID with optimistic locking version check."""
        raise NotImplementedError

    async def update_draft(self, draft_id: UUID, expected_version: int, **kwargs: Any) -> Draft | None:
        """Update draft with optimistic locking. Returns None if version mismatch."""
        raise NotImplementedError

    async def delete_draft(self, draft_id: UUID) -> bool:
        """Delete draft by ID."""
        raise NotImplementedError

    async def list_drafts(
        self,
        *,
        workspace_id: UUID | None = None,
        story_id: UUID | None = None,
        source_video_id: UUID | None = None,
        candidate_id: UUID | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[Draft]:
        """List drafts with filtering and pagination."""
        raise NotImplementedError

    async def count_drafts(
        self,
        *,
        workspace_id: UUID | None = None,
        story_id: UUID | None = None,
        source_video_id: UUID | None = None,
        candidate_id: UUID | None = None,
        status: str | None = None,
    ) -> int:
        """Count drafts with filtering."""
        raise NotImplementedError

    # Draft Version methods
    async def create_version(self, **kwargs: Any) -> DraftVersion:
        """Create a new draft version."""
        raise NotImplementedError

    async def get_version_by_id(self, version_id: UUID) -> DraftVersion | None:
        """Get version by ID."""
        raise NotImplementedError

    async def get_draft_versions(
        self,
        draft_id: UUID,
        *,
        skip: int = 0,
        limit: int = 50,
    ) -> list[DraftVersion]:
        """Get version history for a draft."""
        raise NotImplementedError

    async def get_latest_version(self, draft_id: UUID) -> DraftVersion | None:
        """Get the latest version for a draft."""
        raise NotImplementedError

    # Timeline methods
    async def create_track(self, **kwargs: Any) -> TimelineTrack:
        """Create a new timeline track."""
        raise NotImplementedError

    async def get_track_by_id(self, track_id: UUID, *, with_clips: bool = False) -> TimelineTrack | None:
        """Get track by ID with optional clips loading."""
        raise NotImplementedError

    async def update_track(self, track_id: UUID, **kwargs: Any) -> TimelineTrack | None:
        """Update track by ID."""
        raise NotImplementedError

    async def delete_track(self, track_id: UUID) -> bool:
        """Delete track by ID."""
        raise NotImplementedError

    async def list_tracks_for_draft(self, draft_id: UUID) -> list[TimelineTrack]:
        """List all tracks for a draft ordered by track_index."""
        raise NotImplementedError

    async def reorder_tracks(self, draft_id: UUID, track_order: list[tuple[UUID, int]]) -> list[TimelineTrack]:
        """Reorder tracks by updating track_index for each track_id."""
        raise NotImplementedError

    async def create_clip(self, **kwargs: Any) -> TimelineClip:
        """Create a new timeline clip."""
        raise NotImplementedError

    async def get_clip_by_id(self, clip_id: UUID) -> TimelineClip | None:
        """Get clip by ID."""
        raise NotImplementedError

    async def update_clip(self, clip_id: UUID, **kwargs: Any) -> TimelineClip | None:
        """Update clip by ID."""
        raise NotImplementedError

    async def delete_clip(self, clip_id: UUID) -> bool:
        """Delete clip by ID."""
        raise NotImplementedError

    async def list_clips_for_track(self, track_id: UUID) -> list[TimelineClip]:
        """List all clips for a track ordered by start_time."""
        raise NotImplementedError

    async def move_clip(self, clip_id: UUID, new_track_id: UUID, new_start_time: int) -> TimelineClip | None:
        """Move clip to a different track and/or time position."""
        raise NotImplementedError

    async def trim_clip(self, clip_id: UUID, expected_version: int, new_start_time: int | None = None, new_end_time: int | None = None) -> TimelineClip | None:
        """Trim clip by updating start_time and/or end_time with optimistic locking."""
        raise NotImplementedError

    async def resize_clip(self, clip_id: UUID, expected_version: int, new_duration: int) -> TimelineClip | None:
        """Resize clip by changing end_time while keeping start_time fixed with optimistic locking."""
        raise NotImplementedError

    async def get_adjacent_clips(self, track_id: UUID, position: int, *, exclude_clip_id: UUID | None = None, threshold: int = 1000) -> tuple[TimelineClip | None, TimelineClip | None]:
        """Get clips immediately before and after a position on a track for snap logic.
        
        Returns (clip_before, clip_after) where clip_before.end_time <= position and 
        clip_after.start_time >= position, within threshold milliseconds.
        """
        raise NotImplementedError

    async def snap_clip(self, clip_id: UUID, expected_version: int, target_position: int, *, snap_threshold: int = 1000) -> TimelineClip | None:
        """Snap clip to nearest boundary (playhead, clip start/end, track boundaries) with optimistic locking.
        
        Returns updated clip with snapped start_time.
        """
        raise NotImplementedError

    async def update_track_settings(
        self,
        track_id: UUID,
        expected_version: int,
        *,
        is_locked: bool | None = None,
        is_muted: bool | None = None,
        is_solo: bool | None = None,
        volume: float | None = None,
    ) -> TimelineTrack | None:
        """Update track settings (lock, mute, solo, volume) with optimistic locking."""
        raise NotImplementedError

    async def get_version_by_number(self, draft_id: UUID, version_number: int) -> DraftVersion | None:
        """Get a specific version by its version number."""
        raise NotImplementedError

    async def count_draft_versions(self, draft_id: UUID) -> int:
        """Count versions for a draft."""
        raise NotImplementedError

    async def restore_version(self, draft_id: UUID, expected_version: int, version: DraftVersion, created_by: str) -> Draft | None:
        """Restore draft to a previous version (creates new version)."""
        raise NotImplementedError

    async def delete_tracks_for_draft(self, draft_id: UUID) -> bool:
        """Delete all tracks for a draft."""
        raise NotImplementedError

    async def apply_ai_edit(
        self,
        draft_id: UUID,
        expected_version: int,
        instruction: str,
        track_id: UUID | None = None,
    ) -> dict[str, Any] | None:
        """Apply an allow-listed AI edit instruction to a draft timeline.

        Returns a dict with the edited timeline diff, updated clips, and new version
        for before/after preview and undo/redo support.
        """
        raise NotImplementedError


class DraftRepository(DraftRepositoryBase):
    """Implementation of DraftRepositoryBase."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_draft(self, **kwargs: Any) -> Draft:
        # Extract created_by from kwargs and store in metadata
        created_by = kwargs.pop("created_by", None)
        metadata = kwargs.get("metadata", {}) or {}
        if created_by:
            metadata["created_by"] = created_by
        kwargs["metadata"] = metadata

        draft = Draft(**kwargs)
        self.session.add(draft)
        await self.session.flush()
        await self.session.refresh(draft)

        # Create initial version
        version = DraftVersion(
            draft_id=draft.id,
            version=1,
            title=draft.title,
            description=draft.description,
            timeline=draft.timeline,
            source_map=draft.source_map,
            metadata=draft.metadata,
            created_by=created_by or "",
            change_summary="Initial version",
        )
        self.session.add(version)
        await self.session.flush()

        return draft

    async def get_draft_by_id(self, draft_id: UUID, *, with_tracks: bool = False, with_versions: bool = False) -> Draft | None:
        query = select(Draft).where(Draft.id == str(draft_id))

        if with_tracks:
            query = query.options(selectinload(Draft.tracks).selectinload(TimelineTrack.clips))
        if with_versions:
            query = query.options(selectinload(Draft.versions))

        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_draft_by_id_with_version(self, draft_id: UUID, expected_version: int) -> Draft | None:
        result = await self.session.execute(
            select(Draft).where(
                Draft.id == str(draft_id),
                Draft.version == expected_version,
            )
        )
        return result.scalar_one_or_none()

    async def update_draft(self, draft_id: UUID, expected_version: int, **kwargs: Any) -> Draft | None:
        draft = await self.get_draft_by_id_with_version(draft_id, expected_version)
        if draft is None:
            return None

        for key, value in kwargs.items():
            setattr(draft, key, value)

        # Increment version on meaningful changes
        if "timeline" in kwargs or "title" in kwargs or "description" in kwargs or "status" in kwargs:
            draft.version += 1

        await self.session.flush()
        await self.session.refresh(draft)
        return draft

    async def delete_draft(self, draft_id: UUID) -> bool:
        draft = await self.get_draft_by_id(draft_id)
        if draft is None:
            return False
        await self.session.delete(draft)
        await self.session.flush()
        return True

    async def list_drafts(
        self,
        *,
        workspace_id: UUID | None = None,
        story_id: UUID | None = None,
        source_video_id: UUID | None = None,
        candidate_id: UUID | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[Draft]:
        query = select(Draft)

        filters = []
        if workspace_id:
            filters.append(Draft.workspace_id == str(workspace_id))
        if story_id:
            filters.append(Draft.story_id == str(story_id))
        if source_video_id:
            filters.append(Draft.source_video_id == str(source_video_id))
        if candidate_id:
            filters.append(Draft.candidate_id == str(candidate_id))
        if status:
            filters.append(Draft.status == status)

        for filter_expr in filters:
            query = query.where(filter_expr)

        if order_by and hasattr(Draft, order_by):
            query = query.order_by(getattr(Draft, order_by))
        else:
            query = query.order_by(Draft.updated_at.desc())

        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_drafts(
        self,
        *,
        workspace_id: UUID | None = None,
        story_id: UUID | None = None,
        source_video_id: UUID | None = None,
        candidate_id: UUID | None = None,
        status: str | None = None,
    ) -> int:
        query = select(func.count(Draft.id))

        filters = []
        if workspace_id:
            filters.append(Draft.workspace_id == str(workspace_id))
        if story_id:
            filters.append(Draft.story_id == str(story_id))
        if source_video_id:
            filters.append(Draft.source_video_id == str(source_video_id))
        if candidate_id:
            filters.append(Draft.candidate_id == str(candidate_id))
        if status:
            filters.append(Draft.status == status)

        for filter_expr in filters:
            query = query.where(filter_expr)

        result = await self.session.execute(query)
        return result.scalar_one()

    async def create_version(self, **kwargs: Any) -> DraftVersion:
        version = DraftVersion(**kwargs)
        self.session.add(version)
        await self.session.flush()
        await self.session.refresh(version)
        return version

    async def get_version_by_id(self, version_id: UUID) -> DraftVersion | None:
        result = await self.session.execute(
            select(DraftVersion).where(DraftVersion.id == str(version_id))
        )
        return result.scalar_one_or_none()

    async def get_draft_versions(
        self,
        draft_id: UUID,
        *,
        skip: int = 0,
        limit: int = 50,
    ) -> list[DraftVersion]:
        result = await self.session.execute(
            select(DraftVersion)
            .where(DraftVersion.draft_id == str(draft_id))
            .order_by(DraftVersion.version.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_latest_version(self, draft_id: UUID) -> DraftVersion | None:
        result = await self.session.execute(
            select(DraftVersion)
            .where(DraftVersion.draft_id == str(draft_id))
            .order_by(DraftVersion.version.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def create_track(self, **kwargs: Any) -> TimelineTrack:
        track = TimelineTrack(**kwargs)
        self.session.add(track)
        await self.session.flush()
        await self.session.refresh(track)
        return track

    async def get_track_by_id(self, track_id: UUID, *, with_clips: bool = False) -> TimelineTrack | None:
        query = select(TimelineTrack).where(TimelineTrack.id == str(track_id))
        if with_clips:
            query = query.options(selectinload(TimelineTrack.clips))
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def update_track(self, track_id: UUID, **kwargs: Any) -> TimelineTrack | None:
        track = await self.get_track_by_id(track_id)
        if track is None:
            return None
        for key, value in kwargs.items():
            setattr(track, key, value)
        await self.session.flush()
        await self.session.refresh(track)
        return track

    async def delete_track(self, track_id: UUID) -> bool:
        track = await self.get_track_by_id(track_id)
        if track is None:
            return False
        await self.session.delete(track)
        await self.session.flush()
        return True

    async def list_tracks_for_draft(self, draft_id: UUID) -> list[TimelineTrack]:
        result = await self.session.execute(
            select(TimelineTrack)
            .where(TimelineTrack.draft_id == str(draft_id))
            .options(selectinload(TimelineTrack.clips))
            .order_by(TimelineTrack.track_index)
        )
        return list(result.scalars().all())

    async def reorder_tracks(self, draft_id: UUID, track_order: list[tuple[UUID, int]]) -> list[TimelineTrack]:
        # Get all tracks for this draft to handle partial reorders
        all_tracks = await self.list_tracks_for_draft(draft_id)
        
        # First pass: assign temporary negative indices to ALL tracks to avoid unique constraint violation
        for i, track in enumerate(all_tracks):
            track.track_index = -1000 - i
        await self.session.flush()

        # Second pass: assign final indices from track_order
        track_ids_in_order = {tid for tid, _ in track_order}
        for track_id, new_index in track_order:
            track = await self.get_track_by_id(track_id)
            if track and track.draft_id == str(draft_id):
                track.track_index = new_index
        
        # For tracks not in track_order, assign them sequential indices starting after max in track_order
        max_new_index = max((idx for _, idx in track_order), default=-1)
        current_index = max_new_index + 1
        for track in all_tracks:
            if track.id not in track_ids_in_order:
                track.track_index = current_index
                current_index += 1
        
        await self.session.flush()
        for track in all_tracks:
            await self.session.refresh(track)
        return all_tracks

    async def create_clip(self, **kwargs: Any) -> TimelineClip:
        clip = TimelineClip(**kwargs)
        self.session.add(clip)
        await self.session.flush()
        await self.session.refresh(clip)
        return clip

    async def get_clip_by_id(self, clip_id: UUID) -> TimelineClip | None:
        result = await self.session.execute(
            select(TimelineClip).where(TimelineClip.id == str(clip_id))
        )
        return result.scalar_one_or_none()

    async def update_clip(self, clip_id: UUID, **kwargs: Any) -> TimelineClip | None:
        clip = await self.get_clip_by_id(clip_id)
        if clip is None:
            return None
        for key, value in kwargs.items():
            setattr(clip, key, value)
        await self.session.flush()
        await self.session.refresh(clip)
        return clip

    async def delete_clip(self, clip_id: UUID) -> bool:
        clip = await self.get_clip_by_id(clip_id)
        if clip is None:
            return False
        await self.session.delete(clip)
        await self.session.flush()
        return True

    async def list_clips_for_track(self, track_id: UUID) -> list[TimelineClip]:
        result = await self.session.execute(
            select(TimelineClip)
            .where(TimelineClip.track_id == str(track_id))
            .order_by(TimelineClip.start_time)
        )
        return list(result.scalars().all())

    async def move_clip(self, clip_id: UUID, new_track_id: UUID, new_start_time: int) -> TimelineClip | None:
        clip = await self.get_clip_by_id(clip_id)
        if clip is None:
            return None
        duration = clip.end_time - clip.start_time
        clip.track_id = str(new_track_id)
        clip.start_time = new_start_time
        clip.end_time = new_start_time + duration
        await self.session.flush()
        await self.session.refresh(clip)
        return clip

    async def trim_clip(self, clip_id: UUID, expected_version: int, new_start_time: int | None = None, new_end_time: int | None = None) -> TimelineClip | None:
        clip = await self.get_clip_by_id(clip_id)
        if clip is None:
            return None
        
        # Verify optimistic locking: get draft version through track
        track = await self.get_track_by_id(UUID(clip.track_id))
        if track is None:
            return None
        draft = await self.get_draft_by_id(UUID(track.draft_id))
        if draft is None or draft.version != expected_version:
            return None  # Optimistic lock conflict
        
        old_start = clip.start_time
        old_end = clip.end_time
        old_source_start = clip.source_start
        old_source_end = clip.source_end

        if new_start_time is not None:
            clip.start_time = new_start_time
        if new_end_time is not None:
            clip.end_time = new_end_time

        if old_source_start is not None and old_source_end is not None:
            old_duration = old_end - old_start
            source_duration = old_source_end - old_source_start
            if old_duration > 0:
                scale = source_duration / old_duration
                clip.source_start = old_source_start + round((clip.start_time - old_start) * scale)
                clip.source_end = old_source_end - round((old_end - clip.end_time) * scale)
                # Validate trimmed bounds stay within source range
                if clip.source_start < old_source_start or clip.source_end > old_source_end:
                    return None  # Trim bounds exceed source bounds
                if clip.source_start > clip.source_end:
                    return None  # Source bounds crossed
        # Ensure valid duration (minimum 1000ms)
        if clip.end_time <= clip.start_time:
            return None  # Invalid duration
        # Enforce minimum duration (1000ms)
        if clip.end_time - clip.start_time < 1000:
            return None  # Duration too short
        
        # Increment draft version on meaningful clip change
        draft.version += 1
        
        await self.session.flush()
        await self.session.refresh(clip)
        return clip

    async def resize_clip(self, clip_id: UUID, expected_version: int, new_duration: int) -> TimelineClip | None:
        clip = await self.get_clip_by_id(clip_id)
        if clip is None:
            return None
        
        # Verify optimistic locking: get draft version through track
        track = await self.get_track_by_id(UUID(clip.track_id))
        if track is None:
            return None
        draft = await self.get_draft_by_id(UUID(track.draft_id))
        if draft is None or draft.version != expected_version:
            return None  # Optimistic lock conflict
        
        # Enforce minimum duration
        if new_duration < 1000:
            return None
        
        old_end = clip.end_time
        old_source_start = clip.source_start
        old_source_end = clip.source_end
        old_duration = old_end - clip.start_time
        
        clip.end_time = clip.start_time + new_duration
        
        # Validate source bounds: source mapping must stay within original source range
        if old_source_start is not None and old_source_end is not None:
            source_duration = old_source_end - old_source_start
            scale = source_duration / old_duration if old_duration > 0 else 1.0
            new_source_end = old_source_start + round((clip.end_time - clip.start_time) * scale)
            if new_source_end > old_source_end:
                return None  # Resize bounds exceed source bounds
            if clip.source_start > new_source_end:
                return None  # Source bounds crossed
            clip.source_end = new_source_end
        
        # Increment draft version on meaningful clip change
        draft.version += 1
        
        await self.session.flush()
        await self.session.refresh(clip)
        return clip

    async def get_adjacent_clips(self, track_id: UUID, position: int, *, exclude_clip_id: UUID | None = None, threshold: int = 1000) -> tuple[TimelineClip | None, TimelineClip | None]:
        """Get clips immediately before and after a position on a track for snap logic.
        
        Returns (clip_before, clip_after) where clip_before.end_time <= position and 
        clip_after.start_time >= position, within threshold milliseconds.
        """
        # Get clip before (greatest end_time <= position)
        query_before = select(TimelineClip).where(
            TimelineClip.track_id == str(track_id),
            TimelineClip.end_time <= position,
        )
        if exclude_clip_id:
            query_before = query_before.where(TimelineClip.id != str(exclude_clip_id))
        query_before = query_before.order_by(TimelineClip.end_time.desc()).limit(1)
        
        # Get clip after (smallest start_time >= position)
        query_after = select(TimelineClip).where(
            TimelineClip.track_id == str(track_id),
            TimelineClip.start_time >= position,
        )
        if exclude_clip_id:
            query_after = query_after.where(TimelineClip.id != str(exclude_clip_id))
        query_after = query_after.order_by(TimelineClip.start_time.asc()).limit(1)
        
        result_before = await self.session.execute(query_before)
        result_after = await self.session.execute(query_after)
        
        clip_before = result_before.scalar_one_or_none()
        clip_after = result_after.scalar_one_or_none()
        
        # Check if within threshold
        if clip_before and (position - clip_before.end_time) > threshold:
            clip_before = None
        if clip_after and (clip_after.start_time - position) > threshold:
            clip_after = None
            
        return (clip_before, clip_after)

    async def snap_clip(self, clip_id: UUID, expected_version: int, target_position: int, *, snap_threshold: int = 1000) -> TimelineClip | None:
        """Snap clip to nearest boundary (playhead, clip start/end, track boundaries) with optimistic locking.
        
        Returns updated clip with snapped start_time.
        """
        clip = await self.get_clip_by_id(clip_id)
        if clip is None:
            return None
        
        # Verify optimistic locking: get draft version through track
        track = await self.get_track_by_id(UUID(clip.track_id))
        if track is None:
            return None
        draft = await self.get_draft_by_id(UUID(track.draft_id))
        if draft is None or draft.version != expected_version:
            return None  # Optimistic lock conflict
            
        # Get adjacent clips for snapping
        clip_before, clip_after = await self.get_adjacent_clips(
            UUID(clip.track_id), 
            target_position, 
            exclude_clip_id=clip_id, 
            threshold=snap_threshold
        )
        
        snapped_position = target_position
        
        # Snap to end of clip before
        if clip_before and abs(target_position - clip_before.end_time) <= snap_threshold:
            snapped_position = clip_before.end_time
        # Snap to start of clip after
        elif clip_after and abs(clip_after.start_time - target_position) <= snap_threshold:
            snapped_position = clip_after.start_time
            
        # Update clip position
        duration = clip.end_time - clip.start_time
        clip.start_time = snapped_position
        clip.end_time = snapped_position + duration
        
        # Increment draft version on meaningful clip change
        draft.version += 1
        
        await self.session.flush()
        await self.session.refresh(clip)
        return clip

    async def apply_ai_edit(
        self,
        draft_id: UUID,
        expected_version: int,
        instruction: str,
        track_id: UUID | None = None,
    ) -> dict[str, Any] | None:
        """Apply an allow-listed AI edit instruction to a draft timeline.

        Parses the natural-language instruction via the CLIP-007 allow-listed AI edit
        parser, validates bounds against source/timeline constraints, and returns a
        before/after preview diff plus the new draft version for undo/redo support.
        """
        from app.services.ai_edit_parser import AIEditParseError, parse_ai_edit_instruction

        draft = await self.get_draft_by_id(draft_id)
        if draft is None or draft.version != expected_version:
            return None  # Optimistic lock conflict

        before_timeline = deepcopy(draft.timeline) if draft.timeline else {}
        try:
            parsed = parse_ai_edit_instruction(instruction)
        except AIEditParseError:
            return None

        operation = parsed.get("operation")

        # Get the draft's tracks (in order) to resolve a default track if not specified
        tracks = await self.list_tracks_for_draft(draft_id)
        if not tracks:
            return None

        target_track_id = track_id
        if target_track_id is None:
            # Default to the first video track
            target_track_id = next((t.id for t in tracks if t.track_type == "video"), tracks[0].id)
        target_track_id_str = str(target_track_id)

        clips = await self.list_clips_for_track(target_track_id)
        clips.sort(key=lambda c: c.start_time)

        # Snapshot affected clips before mutation for preview diff
        before_clips = [
            {
                "id": str(c.id),
                "start_time": c.start_time,
                "end_time": c.end_time,
                "source_start": c.source_start,
                "source_end": c.source_end,
                "properties": deepcopy(c.properties),
                "metadata": deepcopy(c.metadata),
            }
            for c in clips
        ]

        after_clips: list[dict[str, Any]] = []
        change_summary = ""

        if operation == "TrimRange":
            start_ms = parsed.get("start_ms")
            end_ms = parsed.get("end_ms")
            if not clips:
                return None
            target_clip = clips[0]
            old_start = target_clip.start_time
            old_end = target_clip.end_time
            new_start = old_start if start_ms is None else old_start + start_ms
            new_end = old_end if end_ms is None else old_end - end_ms
            if new_start < 0 or new_end <= new_start or new_end - new_start < 1000:
                return None
            if target_clip.source_start is not None and target_clip.source_end is not None:
                old_duration = old_end - old_start
                source_duration = target_clip.source_end - target_clip.source_start
                scale = source_duration / old_duration if old_duration > 0 else 1.0
                new_source_start = target_clip.source_start + round((new_start - old_start) * scale)
                new_source_end = target_clip.source_end - round((old_end - new_end) * scale)
                if new_source_start < target_clip.source_start or new_source_end > target_clip.source_end:
                    return None  # Source bounds exceeded
                if new_source_start > new_source_end:
                    return None  # Source bounds crossed
                target_clip.source_start = new_source_start
                target_clip.source_end = new_source_end
            target_clip.start_time = new_start
            target_clip.end_time = new_end
            change_summary = f"AI trim: {start_ms}ms from start" if start_ms else f"AI trim: {end_ms}ms from end"
            after_clips.append(
                {
                    "id": str(target_clip.id),
                    "start_time": target_clip.start_time,
                    "end_time": target_clip.end_time,
                    "source_start": target_clip.source_start,
                    "source_end": target_clip.source_end,
                    "properties": deepcopy(target_clip.properties),
                    "metadata": deepcopy(target_clip.metadata),
                }
            )

        elif operation == "SplitAt":
            split_time = parsed.get("time_ms")
            if not clips:
                return None
            target_clip = clips[0]
            if split_time <= target_clip.start_time or split_time >= target_clip.end_time:
                return None  # Split point outside clip bounds
            # Left clip retains original id; right clip gets new id
            left_id = str(target_clip.id)
            right_id = str(uuid4())
            source_start = target_clip.source_start if target_clip.source_start is not None else 0
            source_end = target_clip.source_end if target_clip.source_end is not None else target_clip.end_time
            timeline_duration = target_clip.end_time - target_clip.start_time
            source_duration = source_end - source_start
            split_offset = round((split_time - target_clip.start_time) / timeline_duration * source_duration) if timeline_duration > 0 else 0
            right_source_start = source_start + split_offset

            target_clip.end_time = split_time
            if target_clip.source_start is not None:
                target_clip.source_end = right_source_start

            right_clip = TimelineClip(
                id=right_id,
                track_id=str(target_clip.track_id),
                clip_type=target_clip.clip_type,
                source_ref_id=target_clip.source_ref_id,
                source_ref_type=target_clip.source_ref_type,
                start_time=split_time,
                end_time=target_clip.end_time,
                source_start=right_source_start,
                source_end=source_end,
                properties=deepcopy(target_clip.properties),
                metadata=deepcopy(target_clip.metadata),
            )
            self.session.add(right_clip)

            change_summary = f"AI split at {split_time}ms"
            after_clips = [
                {
                    "id": left_id,
                    "start_time": target_clip.start_time,
                    "end_time": target_clip.end_time,
                    "source_start": target_clip.source_start,
                    "source_end": target_clip.source_end,
                    "properties": deepcopy(target_clip.properties),
                    "metadata": deepcopy(target_clip.metadata),
                },
                {
                    "id": right_id,
                    "start_time": split_time,
                    "end_time": target_clip.end_time,
                    "source_start": right_source_start,
                    "source_end": source_end,
                    "properties": deepcopy(target_clip.properties),
                    "metadata": deepcopy(target_clip.metadata),
                },
            ]

        elif operation == "SetAspectRatio":
            aspect_ratio = parsed.get("aspect_ratio")
            for c in clips:
                props = deepcopy(c.properties)
                props["aspect_ratio"] = aspect_ratio
                c.properties = props
            change_summary = f"AI set aspect ratio to {aspect_ratio}"
            after_clips = [
                {
                    "id": str(c.id),
                    "start_time": c.start_time,
                    "end_time": c.end_time,
                    "source_start": c.source_start,
                    "source_end": c.source_end,
                    "properties": deepcopy(c.properties),
                    "metadata": deepcopy(c.metadata),
                }
                for c in clips
            ]

        elif operation == "AddBrollCue":
            cue_time_ms = parsed.get("time_ms")
            cue_clip = TimelineClip(
                id=str(uuid4()),
                track_id=target_track_id_str,
                clip_type="broll",
                source_ref_id=None,
                source_ref_type=None,
                start_time=cue_time_ms,
                end_time=cue_time_ms + 5000,  # default 5s broll cue
                source_start=None,
                source_end=None,
                properties={"broll_cue": True, "cue_time_ms": cue_time_ms},
                metadata={},
            )
            self.session.add(cue_clip)
            change_summary = f"AI add b-roll cue at {cue_time_ms}ms"
            after_clips = [
                {
                    "id": str(cue_clip.id),
                    "start_time": cue_clip.start_time,
                    "end_time": cue_clip.end_time,
                    "source_start": cue_clip.source_start,
                    "source_end": cue_clip.source_end,
                    "properties": deepcopy(cue_clip.properties),
                    "metadata": deepcopy(cue_clip.metadata),
                }
            ]

        elif operation == "AdjustAudioGain":
            gain_db = parsed.get("gain_db")
            for c in clips:
                if c.clip_type == "audio":
                    props = deepcopy(c.properties)
                    props["audio_gain_db"] = gain_db
                    c.properties = props
            change_summary = f"AI adjust audio gain by {gain_db} dB"
            after_clips = [
                {
                    "id": str(c.id),
                    "start_time": c.start_time,
                    "end_time": c.end_time,
                    "source_start": c.source_start,
                    "source_end": c.source_end,
                    "properties": deepcopy(c.properties),
                    "metadata": deepcopy(c.metadata),
                }
                for c in clips
            ]

        else:
            return None  # Unsupported operation

        # Increment draft version
        draft.version += 1

        # Create version snapshot for undo/redo
        version = DraftVersion(
            id=str(uuid4()),
            draft_id=str(draft_id),
            version=draft.version,
            title=draft.title,
            description=draft.description,
            timeline=draft.timeline,
            source_map=draft.source_map,
            metadata=draft.metadata,
            created_by="system",  # TODO: replace with actual user
            change_summary=change_summary,
        )
        self.session.add(version)

        await self.session.flush()

        return {
            "draft_id": str(draft_id),
            "version": draft.version,
            "operation": operation,
            "change_summary": change_summary,
            "before": before_clips,
            "after": after_clips,
            "track_id": target_track_id_str,
        }

    async def update_track_settings(
        self,
        track_id: UUID,
        expected_version: int,
        *,
        is_locked: bool | None = None,
        is_muted: bool | None = None,
        is_solo: bool | None = None,
        volume: float | None = None,
    ) -> TimelineTrack | None:
        """Update track settings (lock, mute, solo, volume) with optimistic locking."""
        track = await self.get_track_by_id(track_id)
        if track is None:
            return None
        
        # Verify optimistic locking: check draft version
        draft = await self.get_draft_by_id(UUID(track.draft_id))
        if draft is None or draft.version != expected_version:
            return None  # Optimistic lock conflict
        
        if is_locked is not None:
            track.is_locked = is_locked
        if is_muted is not None:
            track.is_muted = is_muted
        if is_solo is not None:
            track.is_solo = is_solo
        if volume is not None:
            track.volume = volume
        
        # Increment draft version on meaningful track settings change
        draft.version += 1
        
        await self.session.flush()
        await self.session.refresh(track)
        return track

    async def get_version_by_number(self, draft_id: UUID, version_number: int) -> DraftVersion | None:
        result = await self.session.execute(
            select(DraftVersion).where(
                DraftVersion.draft_id == str(draft_id),
                DraftVersion.version == version_number,
            )
        )
        return result.scalar_one_or_none()

    async def count_draft_versions(self, draft_id: UUID) -> int:
        result = await self.session.execute(
            select(func.count(DraftVersion.id)).where(DraftVersion.draft_id == str(draft_id))
        )
        return result.scalar_one()

    async def restore_version(self, draft_id: UUID, expected_version: int, version: DraftVersion, created_by: str) -> Draft | None:
        draft = await self.get_draft_by_id_with_version(draft_id, expected_version)
        if draft is None:
            return None

        # Restore draft state from version
        draft.title = version.title
        draft.description = version.description
        draft.timeline = version.timeline
        draft.source_map = version.source_map
        draft.metadata = version.metadata
        draft.version += 1

        # Create new version for the restore
        new_version = DraftVersion(
            draft_id=draft.id,
            version=draft.version,
            title=draft.title,
            description=draft.description,
            timeline=draft.timeline,
            source_map=draft.source_map,
            metadata=draft.metadata,
            created_by=created_by,
            change_summary=f"Restored from version {version.version}",
        )
        self.session.add(new_version)

        await self.session.flush()
        await self.session.refresh(draft)
        return draft

    async def delete_tracks_for_draft(self, draft_id: UUID) -> bool:
        # Delete all tracks (cascades to clips via FK)
        result = await self.session.execute(
            select(TimelineTrack).where(TimelineTrack.draft_id == str(draft_id))
        )
        tracks = result.scalars().all()
        for track in tracks:
            await self.session.delete(track)
        await self.session.flush()
        return True