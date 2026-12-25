"""CLIP-STUDIO-001: Drafts API Endpoints."""

from copy import deepcopy
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_principal, get_current_workspace_id
from app.db.session import get_db
from app.repositories.draft_repository import DraftRepository
from app.schemas.common import MessageResponse, PaginatedResponse, PaginationParams
from app.schemas.draft import (
    DraftCreate,
    DraftUpdate,
    DraftResponse,
    DraftDetailResponse,
    DraftListParams,
    TimelineRead,
    TimelineWrite,
    AutosaveRequest,
    AutosaveResponse,
    ClipTrimRequest,
    ClipSnapRequest,
    ClipSplitRequest,
    ClipMergeRequest,
    ClipCaptionRequest,
    ClipCropRequest,
    TrackSettingsUpdate,
    AdjacentClipsResponse,
    TimelineClipResponse,
    TimelineEditResponse,
)
from app.services.auth import AuthPrincipal
from app.services.edit_operations import (
    EditOperationError,
    apply_caption,
    apply_crop,
    merge_adjacent_clips,
    split_clip,
)

router = APIRouter(prefix="/drafts", tags=["drafts"])


def _check_workspace_membership(principal: AuthPrincipal, workspace_id: UUID) -> None:
    """Verify the authenticated user is a member of the workspace."""
    if str(principal.workspace_id) != str(workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: not a member of this workspace",
        )


async def _check_clip_belongs_to_draft(repo: DraftRepository, draft_id: UUID, clip_id: UUID) -> tuple[Any, Any]:
    clip = await repo.get_clip_by_id(clip_id)
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    track = await repo.get_track_by_id(UUID(clip.track_id))
    if not track or str(track.draft_id) != str(draft_id):
        raise HTTPException(status_code=404, detail="Clip not found in draft")
    return clip, track


async def _record_edit_version(
    repo: DraftRepository,
    draft: Any,
    principal: AuthPrincipal,
    change_summary: str,
) -> None:
    tracks = await repo.list_tracks_for_draft(draft.id)
    timeline_snapshot = {
        "tracks": [
            {
                "id": track.id,
                "track_index": track.track_index,
                "track_type": track.track_type,
                "name": track.name,
                "is_locked": track.is_locked,
                "is_muted": track.is_muted,
                "is_solo": track.is_solo,
            }
            for track in tracks
        ],
        "clips": [
            {
                "id": clip.id,
                "track_id": clip.track_id,
                "clip_type": clip.clip_type,
                "source_ref_id": clip.source_ref_id,
                "source_start": clip.source_start,
                "source_end": clip.source_end,
                "start_time": clip.start_time,
                "end_time": clip.end_time,
                "properties": clip.properties,
                "metadata": clip.metadata,
            }
            for track in tracks
            for clip in track.clips
        ],
    }
    await repo.create_version(
        draft_id=str(draft.id),
        version=draft.version,
        title=draft.title,
        description=draft.description,
        timeline=timeline_snapshot,
        source_map=draft.source_map,
        metadata=draft.metadata,
        created_by=str(principal.user_id),
        change_summary=change_summary,
    )


@router.post(
    "",
    response_model=DraftResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new draft",
    description="Create a new draft from a source video and optional story/candidate",
)
async def create_draft(
    draft_data: DraftCreate,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    workspace_id: str = Depends(get_current_workspace_id),
) -> DraftResponse:
    """Create a new draft with initial version 1."""
    # Verify workspace membership
    _check_workspace_membership(principal, UUID(workspace_id))

    repo = DraftRepository(db)
    draft_dict = draft_data.model_dump(mode="json")
    draft_dict["workspace_id"] = workspace_id
    draft_dict["created_by"] = principal.user_id
    
    draft = await repo.create_draft(**draft_dict)
    await db.commit()
    
    return DraftResponse.model_validate(draft)


@router.get(
    "",
    response_model=PaginatedResponse[DraftResponse],
    summary="List drafts",
    description="List all drafts with pagination and filtering",
)
async def list_drafts(
    workspace_id: UUID | None = None,
    story_id: UUID | None = None,
    source_video_id: UUID | None = None,
    candidate_id: UUID | None = None,
    draft_status: str | None = None,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> PaginatedResponse[DraftResponse]:
    """List drafts with pagination and filtering."""
    # Default to current workspace if not specified
    effective_workspace_id = workspace_id or UUID(current_workspace_id)
    
    # Verify workspace membership
    _check_workspace_membership(principal, effective_workspace_id)
    
    repo = DraftRepository(db)
    drafts = await repo.list_drafts(
        workspace_id=effective_workspace_id,
        story_id=story_id,
        source_video_id=source_video_id,
        candidate_id=candidate_id,
        status=draft_status,
        skip=pagination.offset,
        limit=pagination.limit,
    )
    
    total = await repo.count_drafts(
        workspace_id=effective_workspace_id,
        story_id=story_id,
        source_video_id=source_video_id,
        candidate_id=candidate_id,
        status=draft_status,
    )
    
    return PaginatedResponse.create(
        items=[DraftResponse.model_validate(d) for d in drafts],
        total=total,
        params=pagination,
    )


@router.get(
    "/{draft_id}",
    response_model=DraftDetailResponse,
    summary="Get draft by ID",
    description="Get a specific draft by its ID with tracks and versions",
)
async def get_draft(
    draft_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> DraftDetailResponse:
    """Get draft by ID with access control and relations."""
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id, with_tracks=True, with_versions=True)
    
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    # Convert to detail response with tracks and versions
    response = DraftDetailResponse.model_validate(draft)
    response.tracks = [
        track for track in draft.tracks
    ]
    response.versions = [
        version for version in draft.versions
    ]
    
    return response


@router.patch(
    "/{draft_id}",
    response_model=DraftResponse,
    summary="Update draft",
    description="Update draft metadata (title, description, status) with optimistic locking using If-Match header",
)
async def update_draft(
    draft_id: UUID,
    draft_update: DraftUpdate,
    if_match: int = Header(..., alias="If-Match", description="Expected version for optimistic locking"),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> DraftResponse:
    """Update draft with optimistic locking using If-Match header."""
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id)
    
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    # Verify If-Match header matches current version
    if if_match != draft.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Draft was modified by another user. Please refresh and try again.",
        )
    
    # Update draft with optimistic locking
    update_data = draft_update.model_dump(exclude_unset=True)
    updated_draft = await repo.update_draft(
        draft_id=draft_id,
        expected_version=draft.version,
        **update_data,
    )
    
    if not updated_draft:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Draft was modified by another user. Please refresh and try again.",
        )
    
    await db.commit()
    return DraftResponse.model_validate(updated_draft)


@router.delete(
    "/{draft_id}",
    response_model=MessageResponse,
    summary="Delete draft",
    description="Delete a draft and all its versions, tracks, and clips",
)
async def delete_draft(
    draft_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> MessageResponse:
    """Delete draft with cascade."""
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id)
    
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    await repo.delete_draft(draft_id)
    await db.commit()
    
    return MessageResponse(message=f"Draft {draft_id} deleted successfully")


@router.get(
    "/{draft_id}/timeline",
    response_model=TimelineRead,
    summary="Get draft timeline",
    description="Get the complete timeline with all tracks and clips",
)
async def get_draft_timeline(
    draft_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> TimelineRead:
    """Get draft timeline."""
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id, with_tracks=True)
    
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    tracks = await repo.list_tracks_for_draft(draft_id)
    
    # Calculate total duration
    total_duration = 0
    for track in tracks:
        for clip in track.clips:
            if clip.end_time > total_duration:
                total_duration = clip.end_time
    
    return TimelineRead(
        tracks=tracks,
        total_duration_ms=total_duration,
    )


@router.put(
    "/{draft_id}/timeline",
    response_model=TimelineRead,
    summary="Replace draft timeline",
    description="Replace the entire timeline (tracks and clips) atomically",
)
async def replace_draft_timeline(
    draft_id: UUID,
    timeline: TimelineWrite,
    if_match: int | None = Header(default=None, alias="If-Match"),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> TimelineRead:
    """Replace entire timeline atomically."""
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id)
    
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    if (
        if_match is not None
        and if_match != draft.version
    ) or (
        timeline.expected_version > 0
        and timeline.expected_version != draft.version
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Draft was modified by another user",
        )
    
    # Delete existing tracks (cascades to clips)
    await repo.delete_tracks_for_draft(draft_id)
    
    # Create new tracks and clips
    # Manually construct dicts to ensure UUIDs are strings for SQLAlchemy
    for track_data in timeline.tracks:
        clips_data = track_data.clips
        
        # Build track dict manually
        track_dict = {
            "draft_id": str(draft_id),
            "track_index": track_data.track_index,
            "track_type": track_data.track_type,
            "name": track_data.name,
            "is_enabled": track_data.is_enabled,
            "is_locked": track_data.is_locked,
            "volume": track_data.volume,
            "metadata": track_data.metadata or {},
        }
        
        track = await repo.create_track(
            **track_dict,
        )
        
        for clip_data in clips_data:
            # Build clip dict manually with explicit string conversion
            clip_dict = {
                "track_id": str(track.id),
                "clip_type": clip_data.clip_type,
                "source_ref_id": str(clip_data.source_ref_id) if clip_data.source_ref_id else None,
                "source_ref_type": clip_data.source_ref_type,
                "start_time": clip_data.start_time,
                "end_time": clip_data.end_time,
                "source_start": clip_data.source_start,
                "source_end": clip_data.source_end,
                "properties": clip_data.properties or {},
                "metadata": clip_data.metadata or {},
            }
            await repo.create_clip(
                **clip_dict,
            )
    
    # Update draft version and timeline - use JSON mode to convert UUIDs to strings
    updated_draft = await repo.update_draft(
        draft_id=draft_id,
        expected_version=draft.version,
        timeline=timeline.model_dump(mode="json"),
    )
    if updated_draft is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Draft was modified by another user",
        )
    
    await db.commit()
    
    # Return updated timeline
    tracks = await repo.list_tracks_for_draft(draft_id)
    total_duration = 0
    for track in tracks:
        for clip in track.clips:
            if clip.end_time > total_duration:
                total_duration = clip.end_time
    
    return TimelineRead(
        tracks=tracks,
        total_duration_ms=total_duration,
        version=updated_draft.version,
    )


@router.post(
    "/{draft_id}/autosave",
    response_model=AutosaveResponse,
    summary="Autosave draft",
    description="Autosave draft with optimistic locking and conflict detection",
)
async def autosave_draft(
    draft_id: UUID,
    autosave_data: AutosaveRequest,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> AutosaveResponse:
    """Autosave draft with optimistic locking."""
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id)
    
    if not draft:
        return AutosaveResponse(
            success=False,
            error=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    # Try to update with expected version
    update_data = {}
    if autosave_data.timeline is not None:
        update_data["timeline"] = autosave_data.timeline
    if autosave_data.source_map is not None:
        update_data["source_map"] = autosave_data.source_map
    if autosave_data.metadata is not None:
        update_data["metadata"] = autosave_data.metadata
    
    if not update_data:
        return AutosaveResponse(
            success=True,
            draft=DraftResponse.model_validate(draft),
        )
    
    updated_draft = await repo.update_draft(
        draft_id=draft_id,
        expected_version=autosave_data.version,
        **update_data,
    )
    
    if not updated_draft:
        return AutosaveResponse(
            success=False,
            error="Draft was modified by another user. Please refresh and try again.",
            conflict=True,
        )
    
    await db.commit()
    
    return AutosaveResponse(
        success=True,
        draft=DraftResponse.model_validate(updated_draft),
    )


# =========================================================================
# CLIP-003: Timeline Clip & Track Operations
# =========================================================================


@router.patch(
    "/{draft_id}/clips/{clip_id}",
    response_model=TimelineClipResponse,
    summary="Update clip position and duration",
    description="Trim or move a clip by updating its start_time and/or end_time",
)
async def update_clip(
    draft_id: UUID,
    clip_id: UUID,
    clip_update: ClipTrimRequest,
    if_match: int = Header(..., alias="If-Match", description="Expected version for optimistic locking"),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> TimelineClipResponse:
    """Update clip start_time and/or end_time (trim or move)."""
    repo = DraftRepository(db)
    
    # Get draft to verify workspace membership and version
    draft = await repo.get_draft_by_id(draft_id)
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )

    clip, track = await _check_clip_belongs_to_draft(repo, draft_id, clip_id)
    
    if str(draft.id) != str(draft_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    # Verify If-Match header matches current draft version
    if if_match != draft.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Draft was modified by another user. Please refresh and try again.",
        )
    
    # Get track to check if locked
    if track.is_locked:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot modify clip on locked track",
        )
    
    # Prepare update data
    update_data = clip_update.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update fields provided",
        )
    
    # Update clip
    updated_clip = await repo.trim_clip(
        clip_id=clip_id,
        expected_version=draft.version,
        new_start_time=update_data.get("start_time"),
        new_end_time=update_data.get("end_time"),
    )
    
    if not updated_clip:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Clip was modified by another user. Please refresh and try again.",
        )
    
    await _record_edit_version(repo, draft, principal, "Trim clip")
    await db.commit()
    return TimelineClipResponse.model_validate(updated_clip)


@router.post(
    "/{draft_id}/clips/{clip_id}/split",
    response_model=TimelineEditResponse,
)
async def split_timeline_clip(
    draft_id: UUID,
    clip_id: UUID,
    split_request: ClipSplitRequest,
    if_match: int = Header(..., alias="If-Match"),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
) -> TimelineEditResponse:
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft or clip not found")
    clip, track = await _check_clip_belongs_to_draft(repo, draft_id, clip_id)
    _check_workspace_membership(principal, draft.workspace_id)
    if if_match != draft.version:
        raise HTTPException(status_code=409, detail="Draft was modified by another user")
    track = await repo.get_track_by_id(UUID(clip.track_id))
    if not track or str(track.draft_id) != str(draft_id) or track.is_locked:
        raise HTTPException(status_code=409, detail="Clip cannot be edited")

    source = {
        "id": clip.id,
        "start_time": clip.start_time,
        "end_time": clip.end_time,
        "source_start": clip.source_start,
        "source_end": clip.source_end,
        "source_ref_id": clip.source_ref_id,
    }
    try:
        left, right = split_clip(source, split_time=split_request.split_time)
    except EditOperationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    updated_left = await repo.update_clip(
        clip.id,
        end_time=left["end_time"],
        source_end=left["source_end"],
    )
    if not updated_left:
        raise HTTPException(status_code=409, detail="Clip could not be split")

    right_clip = await repo.create_clip(
        track_id=clip.track_id,
        clip_type=clip.clip_type,
        source_ref_id=clip.source_ref_id,
        source_ref_type=clip.source_ref_type,
        start_time=right["start_time"],
        end_time=right["end_time"],
        source_start=right["source_start"],
        source_end=right["source_end"],
        properties=deepcopy(clip.properties),
        metadata={**deepcopy(clip.metadata), "split_from": clip.id},
    )
    draft.version += 1
    await _record_edit_version(repo, draft, principal, "Split clip")
    await db.commit()
    return TimelineEditResponse(
        clips=[
            TimelineClipResponse.model_validate(updated_left),
            TimelineClipResponse.model_validate(right_clip),
        ],
        version=draft.version,
    )


@router.post(
    "/{draft_id}/clips/{clip_id}/merge",
    response_model=TimelineEditResponse,
)
async def merge_timeline_clip(
    draft_id: UUID,
    clip_id: UUID,
    merge_request: ClipMergeRequest,
    if_match: int = Header(..., alias="If-Match"),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
) -> TimelineEditResponse:
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft or clip not found")
    left, left_track = await _check_clip_belongs_to_draft(repo, draft_id, clip_id)
    right, right_track = await _check_clip_belongs_to_draft(repo, draft_id, merge_request.right_clip_id)
    _check_workspace_membership(principal, draft.workspace_id)
    if if_match != draft.version:
        raise HTTPException(status_code=409, detail="Draft was modified by another user")
    left_track = await repo.get_track_by_id(UUID(left.track_id))
    right_track = await repo.get_track_by_id(UUID(right.track_id))
    if (
        not left_track
        or not right_track
        or str(left_track.draft_id) != str(draft_id)
        or str(right_track.draft_id) != str(draft_id)
        or left_track.is_locked
        or right_track.is_locked
        or str(left.track_id) != str(right.track_id)
    ):
        raise HTTPException(status_code=409, detail="Merge requires unlocked adjacent clips on the same track")

    left_source = {
        "id": left.id,
        "start_time": left.start_time,
        "end_time": left.end_time,
        "source_start": left.source_start,
        "source_end": left.source_end,
        "source_ref_id": left.source_ref_id,
    }
    right_source = {
        "id": right.id,
        "start_time": right.start_time,
        "end_time": right.end_time,
        "source_start": right.source_start,
        "source_end": right.source_end,
        "source_ref_id": right.source_ref_id,
    }
    try:
        merged = merge_adjacent_clips(left_source, right_source)
    except EditOperationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    updated = await repo.update_clip(
        left.id,
        end_time=merged["end_time"],
        source_end=merged["source_end"],
        metadata={**deepcopy(left.metadata), "merged_from": right.id},
    )
    if not updated or not await repo.delete_clip(right.id):
        raise HTTPException(status_code=409, detail="Merge could not be completed")
    draft.version += 1
    await _record_edit_version(repo, draft, principal, "Merge clips")
    await db.commit()
    return TimelineEditResponse(
        clips=[TimelineClipResponse.model_validate(updated)],
        version=draft.version,
    )


@router.patch(
    "/{draft_id}/clips/{clip_id}/caption",
    response_model=TimelineEditResponse,
)
async def update_timeline_caption(
    draft_id: UUID,
    clip_id: UUID,
    caption_request: ClipCaptionRequest,
    if_match: int = Header(..., alias="If-Match"),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
) -> TimelineEditResponse:
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft or clip not found")
    clip, track = await _check_clip_belongs_to_draft(repo, draft_id, clip_id)
    _check_workspace_membership(principal, draft.workspace_id)
    if if_match != draft.version:
        raise HTTPException(status_code=409, detail="Draft was modified by another user")
    if track.is_locked:
        raise HTTPException(status_code=409, detail="Cannot modify clip on locked track")

    source = {
        "properties": deepcopy(clip.properties),
        "metadata": deepcopy(clip.metadata),
    }
    try:
        edited = apply_caption(
            source,
            text=caption_request.text,
            start_time=caption_request.start_time,
            end_time=caption_request.end_time,
            style=caption_request.style,
        )
    except EditOperationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    updated = await repo.update_clip(
        clip.id,
        properties=edited["properties"],
        metadata={**deepcopy(clip.metadata), "caption_updated": True},
    )
    if not updated:
        raise HTTPException(status_code=409, detail="Caption could not be updated")
    draft.version += 1
    await _record_edit_version(repo, draft, principal, "Update caption")
    await db.commit()
    return TimelineEditResponse(
        clips=[TimelineClipResponse.model_validate(updated)],
        version=draft.version,
    )


@router.patch(
    "/{draft_id}/clips/{clip_id}/crop",
    response_model=TimelineEditResponse,
)
async def update_timeline_crop(
    draft_id: UUID,
    clip_id: UUID,
    crop_request: ClipCropRequest,
    if_match: int = Header(..., alias="If-Match"),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
) -> TimelineEditResponse:
    repo = DraftRepository(db)
    draft = await repo.get_draft_by_id(draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft or clip not found")
    clip, track = await _check_clip_belongs_to_draft(repo, draft_id, clip_id)
    _check_workspace_membership(principal, draft.workspace_id)
    if if_match != draft.version:
        raise HTTPException(status_code=409, detail="Draft was modified by another user")
    if track.is_locked:
        raise HTTPException(status_code=409, detail="Cannot modify clip on locked track")

    source = {"properties": deepcopy(clip.properties)}
    try:
        edited = apply_crop(
            source,
            top=crop_request.top,
            right=crop_request.right,
            bottom=crop_request.bottom,
            left=crop_request.left,
        )
    except EditOperationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    updated = await repo.update_clip(
        clip.id,
        properties=edited["properties"],
        metadata={**deepcopy(clip.metadata), "crop_updated": True},
    )
    if not updated:
        raise HTTPException(status_code=409, detail="Crop could not be updated")
    draft.version += 1
    await _record_edit_version(repo, draft, principal, "Update crop")
    await db.commit()
    return TimelineEditResponse(
        clips=[TimelineClipResponse.model_validate(updated)],
        version=draft.version,
    )


@router.post(
    "/{draft_id}/clips/{clip_id}/snap",
    response_model=TimelineClipResponse,
    summary="Snap clip to nearest boundary",
    description="Snap a clip to the nearest clip boundary or playhead position",
)
async def snap_clip(
    draft_id: UUID,
    clip_id: UUID,
    snap_request: ClipSnapRequest,
    if_match: int = Header(..., alias="If-Match", description="Expected version for optimistic locking"),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> TimelineClipResponse:
    """Snap clip to nearest boundary (clip edge or playhead)."""
    repo = DraftRepository(db)
    
    # Get draft to verify workspace membership and version
    draft = await repo.get_draft_by_id(draft_id)
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )

    clip, track = await _check_clip_belongs_to_draft(repo, draft_id, clip_id)
    
    if str(draft.id) != str(draft_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    # Verify If-Match header matches current draft version
    if if_match != draft.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Draft was modified by another user. Please refresh and try again.",
        )
    
    # Get track to check if locked
    track = await repo.get_track_by_id(clip.track_id)
    if track and track.is_locked:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot modify clip on locked track",
        )
    
    # Snap clip
    snapped_clip = await repo.snap_clip(
        clip_id=clip_id,
        target_position=snap_request.target_position,
        snap_threshold=snap_request.snap_threshold,
        expected_version=draft.version,
    )
    
    if not snapped_clip:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Clip was modified by another user. Please refresh and try again.",
        )
    
    await _record_edit_version(repo, draft, principal, "Snap clip")
    await db.commit()
    return TimelineClipResponse.model_validate(snapped_clip)


@router.get(
    "/{draft_id}/tracks/{track_id}/clips/adjacent",
    response_model=AdjacentClipsResponse,
    summary="Get adjacent clips for snapping",
    description="Get the clips immediately before and after a given position on a track",
)
async def get_adjacent_clips(
    draft_id: UUID,
    track_id: UUID,
    position: int,
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> AdjacentClipsResponse:
    """Get clips adjacent to a position for snap logic."""
    repo = DraftRepository(db)
    
    # Get draft to verify workspace membership
    draft = await repo.get_draft_by_id(draft_id)
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    # Verify track belongs to draft
    track = await repo.get_track_by_id(track_id)
    if not track or str(track.draft_id) != str(draft_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Track {track_id} not found in draft {draft_id}",
        )
    
    # Get adjacent clips
    adjacent = await repo.get_adjacent_clips(track_id=track_id, position=position)
    
    return AdjacentClipsResponse(
        clip_before=TimelineClipResponse.model_validate(adjacent.clip_before) if adjacent.clip_before else None,
        clip_after=TimelineClipResponse.model_validate(adjacent.clip_after) if adjacent.clip_after else None,
    )


@router.patch(
    "/{draft_id}/tracks/{track_id}/settings",
    response_model=TimelineClipResponse,  # Returns a clip from the track as representative
    summary="Update track settings",
    description="Update track lock, mute, solo, and volume settings",
)
async def update_track_settings(
    draft_id: UUID,
    track_id: UUID,
    settings_update: TrackSettingsUpdate,
    if_match: int = Header(..., alias="If-Match", description="Expected version for optimistic locking"),
    db: AsyncSession = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
    current_workspace_id: str = Depends(get_current_workspace_id),
) -> TimelineClipResponse:
    """Update track settings (lock, mute, solo, volume)."""
    repo = DraftRepository(db)
    
    # Get draft to verify workspace membership and version
    draft = await repo.get_draft_by_id(draft_id)
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Draft {draft_id} not found",
        )
    
    # Verify workspace membership
    _check_workspace_membership(principal, draft.workspace_id)
    
    # Verify If-Match header matches current draft version
    if if_match != draft.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Draft was modified by another user. Please refresh and try again.",
        )
    
    # Verify track belongs to draft
    track = await repo.get_track_by_id(track_id)
    if not track or str(track.draft_id) != str(draft_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Track {track_id} not found in draft {draft_id}",
        )
    
    # Prepare update data
    update_data = settings_update.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update fields provided",
        )
    
    # Update track settings
    updated_track = await repo.update_track_settings(
        track_id=track_id,
        expected_version=draft.version,
        **update_data,
    )
    
    if not updated_track:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Track was modified by another user. Please refresh and try again.",
        )
    
    await db.commit()
    
    # Return a representative clip from the track to confirm update
    # (Track settings don't have a direct response schema; returning first clip as confirmation)
    clips = await repo.list_clips_for_track(track_id)
    if clips:
        return TimelineClipResponse.model_validate(clips[0])
    
    # If no clips, return a dummy response - this shouldn't happen in normal usage
    raise HTTPException(
        status_code=status.HTTP_204_NO_CONTENT,
        detail="Track settings updated successfully",
    )