"""AI-STORY-STUDIO-FOUNDATION-v1: Story Export Service for Clip Studio."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.services.render_broll import validate_broll_assets


# =========================================================================
# Clip Studio Spec Schema (Pydantic Models)
# =========================================================================


class ClipStudioTimeline(BaseModel):
    """Timeline configuration for Clip Studio."""

    fps: float = Field(default=30.0, gt=0)
    duration_frames: int = Field(ge=0)
    duration_seconds: float = Field(ge=0)
    start_timecode: str = Field(default="00:00:00:00")


class ClipStudioTrack(BaseModel):
    """Track in Clip Studio timeline."""

    id: str
    name: str
    type: str = Field(pattern="^(video|audio|caption|broll|effect)$")
    enabled: bool = True
    locked: bool = False
    clips: list["ClipStudioClip"] = Field(default_factory=list)


class ClipStudioClip(BaseModel):
    """Clip (beat) in Clip Studio timeline."""

    id: str
    track_id: str
    name: str
    start_frame: int = Field(ge=0)
    end_frame: int = Field(ge=0)
    duration_frames: int = Field(ge=0)
    source: "ClipStudioClipSource | None" = None
    caption: "ClipStudioCaption | None" = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ClipStudioClipSource(BaseModel):
    """Source media for a clip."""

    media_asset_id: str
    filename: str
    mime_type: str
    duration_frames: int
    duration_seconds: float
    width: int | None = None
    height: int | None = None
    fps: float | None = None


class ClipStudioCaption(BaseModel):
    """Caption data for a clip."""

    text: str
    language: str = Field(default="en")
    start_offset_frames: int = Field(default=0, ge=0)
    end_offset_frames: int = Field(default=0, ge=0)
    style: dict[str, Any] = Field(default_factory=dict)


class ClipStudioAsset(BaseModel):
    """Asset reference in Clip Studio."""

    id: str
    type: str = Field(pattern="^(media|candidate|keyframe|character|template)$")
    name: str
    reference_key: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ClipStudioSettings(BaseModel):
    """Export settings for Clip Studio."""

    format: str = Field(default="clip_studio_json")
    version: str = Field(default="1.0")
    profile: str = Field(default="screenplay")
    target_duration_seconds: float | None = None
    include_captions: bool = True
    include_broll: bool = True
    include_effects: bool = False


class ClipStudioSpec(BaseModel):
    """Complete Clip Studio specification."""

    timeline: ClipStudioTimeline
    tracks: list[ClipStudioTrack]
    assets: list[ClipStudioAsset]
    settings: ClipStudioSettings
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("tracks")
    @classmethod
    def validate_tracks(cls, v: list[ClipStudioTrack]) -> list[ClipStudioTrack]:
        track_types = set()
        for track in v:
            if track.type in track_types:
                # Allow multiple tracks of same type but log warning
                pass
            track_types.add(track.type)
        return v


class ExportMetadata(BaseModel):
    """Metadata about the export."""

    version: str = Field(default="1.0")
    generated_at: datetime
    source_story_id: str
    source_story_title: str
    source_story_version: int
    source_references: dict[str, list[str]] = Field(default_factory=dict)
    beat_count: int
    character_count: int
    candidate_count: int
    total_duration_seconds: float
    warnings: list[str] = Field(default_factory=list)


# =========================================================================
# Export Service Implementation
# =========================================================================


class StoryExport:
    """Story export implementation for Clip Studio."""

    def __init__(self, db_session=None):
        self.db = db_session

    async def build_clip_studio_spec(
        self,
        story: Any,
        beats: list[Any],
        characters: list[Any],
        candidates: list[Any] | None = None,
        media_assets: dict[str, Any] | None = None,
    ) -> ClipStudioSpec:
        """Build Clip Studio JSON spec from story data."""

        # Calculate total duration from beats
        total_duration_frames = 0
        total_duration_seconds = 0.0
        fps = 30.0

        for beat in beats:
            if beat.duration_estimate_minutes:
                beat_duration_seconds = beat.duration_estimate_minutes * 60
                beat_duration_frames = int(beat_duration_seconds * fps)
                total_duration_seconds += beat_duration_seconds
                total_duration_frames += beat_duration_frames

        # Build timeline
        timeline = ClipStudioTimeline(
            fps=fps,
            duration_frames=total_duration_frames,
            duration_seconds=total_duration_seconds,
        )

        # Build tracks
        tracks = []
        current_frame = 0

        # Video track (main clips from candidates)
        video_track = ClipStudioTrack(
            id="track_video_1",
            name="Video",
            type="video",
            clips=[],
        )

        # Caption track
        caption_track = ClipStudioTrack(
            id="track_caption_1",
            name="Captions",
            type="caption",
            clips=[],
        )

        # B-roll track
        broll_track = ClipStudioTrack(
            id="track_broll_1",
            name="B-Roll",
            type="broll",
            clips=[],
        )

        # Build clips for each beat
        for idx, beat in enumerate(beats):
            beat_duration_frames = 0
            if beat.duration_estimate_minutes:
                beat_duration_seconds = beat.duration_estimate_minutes * 60
                beat_duration_frames = int(beat_duration_seconds * fps)

            clip_id = f"clip_{beat.id}"
            start_frame = current_frame
            end_frame = current_frame + beat_duration_frames

            # Find candidate for this beat
            candidate = None
            if beat.candidate_id and candidates:
                candidate = next((c for c in candidates if str(c.id) == str(beat.candidate_id)), None)

            # Find media asset
            media_asset = None
            if candidate and media_assets:
                # Candidate might be a MediaAsset (has 'id') or a Candidate object (has 'media_asset_id')
                candidate_media_asset_id = getattr(candidate, 'media_asset_id', None) or getattr(candidate, 'id', None)
                media_asset = media_assets.get(str(candidate_media_asset_id)) if candidate_media_asset_id else None
            elif media_assets and beat.candidate_id:
                media_asset = media_assets.get(str(beat.candidate_id))

            # Create clip source if media asset available
            clip_source = None
            if media_asset:
                # Safely extract attributes from media_asset
                from uuid import UUID
                def safe_asset_attr(obj, attr, default=None):
                    try:
                        val = getattr(obj, attr, default)
                        if val is not None and not isinstance(val, (str, int, float, bool, type(None), UUID)):
                            return default
                        # Convert UUID to string for serialization
                        if isinstance(val, UUID):
                            return str(val)
                        return val
                    except Exception:
                        return default
                
                clip_source = ClipStudioClipSource(
                    media_asset_id=safe_asset_attr(media_asset, 'id', ''),
                    filename=safe_asset_attr(media_asset, 'filename', 'unknown.mp4'),
                    mime_type=safe_asset_attr(media_asset, 'mime_type', "video/mp4") or "video/mp4",
                    duration_frames=beat_duration_frames,
                    duration_seconds=beat_duration_frames / fps if fps > 0 else 0,
                    width=safe_asset_attr(media_asset, 'width'),
                    height=safe_asset_attr(media_asset, 'height'),
                    fps=safe_asset_attr(media_asset, 'fps') or fps,
                )

            # Create caption from beat content
            caption = None
            if beat.content:
                caption = ClipStudioCaption(
                    text=beat.content,
                    start_offset_frames=0,
                    end_offset_frames=beat_duration_frames,
                )

            # Safely extract serializable metadata from beat
            beat_metadata = {
                "beat_id": str(beat.id),
                "beat_type": getattr(beat, "beat_type", ""),
                "position": getattr(beat, "position", 0),
            }
            
            # Only include optional fields if they are simple types
            for field in ["location", "time_of_day"]:
                value = getattr(beat, field, None)
                if value is not None and isinstance(value, (str, int, float, bool)):
                    beat_metadata[field] = value
            
            # Handle characters - only include if it's a list of strings
            chars = getattr(beat, "characters", None)
            if isinstance(chars, list) and all(isinstance(c, str) for c in chars):
                beat_metadata["characters"] = chars

            video_clip = ClipStudioClip(
                id=clip_id,
                track_id="track_video_1",
                name=beat.title,
                start_frame=start_frame,
                end_frame=end_frame,
                duration_frames=beat_duration_frames,
                source=clip_source,
                caption=caption,
                metadata=beat_metadata,
            )

            video_track.clips.append(video_clip)

            # Add caption to caption track
            if caption:
                caption_clip = ClipStudioClip(
                    id=f"{clip_id}_caption",
                    track_id="track_caption_1",
                    name=f"{beat.title} Caption",
                    start_frame=start_frame,
                    end_frame=end_frame,
                    duration_frames=beat_duration_frames,
                    caption=caption,
                    metadata={"beat_id": str(beat.id)},
                )
                caption_track.clips.append(caption_clip)

            current_frame = end_frame

        tracks.append(video_track)
        tracks.append(caption_track)
        tracks.append(broll_track)

        # Build assets
        assets = []

        # Add media assets
        if media_assets:
            for asset_id, asset in media_assets.items():
                # Safely extract attributes from asset (could be MagicMock in tests)
                def safe_attr(obj, attr, default=None):
                    try:
                        val = getattr(obj, attr, default)
                        # Check if it's a mock or non-serializable type
                        if val is not None:
                            val_type = type(val)
                            # Allow basic serializable types only
                            if not isinstance(val, (str, int, float, bool, type(None))):
                                return default
                        return val
                    except Exception:
                        return default
                
                assets.append(
                    ClipStudioAsset(
                        id=f"asset_media_{asset_id}",
                        type="media",
                        name=safe_attr(asset, 'filename', f"asset_{asset_id}"),
                        reference_key=str(asset_id),
                        metadata={
                            "mime_type": safe_attr(asset, 'mime_type', "video/mp4"),
                            "width": safe_attr(asset, 'width'),
                            "height": safe_attr(asset, 'height'),
                            "duration_seconds": safe_attr(asset, 'duration_seconds'),
                        },
                    )
                )

        # Add candidates
        if candidates:
            for candidate in candidates:
                # Candidate might be a MediaAsset (from endpoint) or a Candidate object
                candidate_id = getattr(candidate, 'id', None)
                candidate_title = getattr(candidate, 'title', None) or getattr(candidate, 'filename', None) or f"Candidate {candidate_id}"
                candidate_media_asset_id = getattr(candidate, 'media_asset_id', None) or candidate_id
                
                # Safely extract numeric values
                def safe_float(val, default=0.0):
                    if isinstance(val, (int, float)):
                        return float(val)
                    try:
                        return float(val)
                    except (TypeError, ValueError):
                        return default
                
                candidate_start_time = safe_float(getattr(candidate, 'start_time', 0.0))
                candidate_end_time = safe_float(getattr(candidate, 'end_time', getattr(candidate, 'duration_seconds', 10.0)))
                candidate_score = getattr(candidate, 'score', None)
                if candidate_score is not None and not isinstance(candidate_score, (int, float)):
                    candidate_score = None
                
                assets.append(
                    ClipStudioAsset(
                        id=f"asset_candidate_{candidate_id}",
                        type="candidate",
                        name=candidate_title,
                        reference_key=str(candidate_id),
                        metadata={
                            "media_asset_id": str(candidate_media_asset_id) if candidate_media_asset_id else None,
                            "start_time": candidate_start_time,
                            "end_time": candidate_end_time,
                            "score": candidate_score,
                        },
                    )
                )

        # Add characters
        for character in characters:
            # Safely extract attributes from character
            def safe_char_attr(obj, attr, default=""):
                val = getattr(obj, attr, default)
                if val is not None and not isinstance(val, (str, int, float, bool, list, type(None))):
                    return default
                return val
            
            assets.append(
                ClipStudioAsset(
                    id=f"asset_character_{getattr(character, 'id', 'unknown')}",
                    type="character",
                    name=safe_char_attr(character, 'name', "Unknown Character"),
                    reference_key=str(getattr(character, 'id', 'unknown')),
                    metadata={
                        "role": safe_char_attr(character, 'role', ""),
                        "description": safe_char_attr(character, 'description', ""),
                        "traits": safe_char_attr(character, 'traits', []),
                    },
                )
            )

        # Add template reference
        if story.template_id:
            assets.append(
                ClipStudioAsset(
                    id=f"asset_template_{story.template_id}",
                    type="template",
                    name="Story Template",
                    reference_key=str(story.template_id),
                    metadata={},
                )
            )

        # Build settings
        settings = ClipStudioSettings(
            profile=story.content_profile if hasattr(story, "content_profile") else "screenplay",
            target_duration_seconds=total_duration_seconds,
        )

        # Build metadata - safely extract story attributes
        def safe_story_attr(obj, attr, default=""):
            try:
                val = getattr(obj, attr, default)
                if val is not None and not isinstance(val, (str, int, float, bool, type(None))):
                    return default
                return val
            except Exception:
                return default
        
        metadata = {
            "story_id": str(story.id),
            "story_title": safe_story_attr(story, "title", "Untitled"),
            "story_version": safe_story_attr(story, "version", 1) if isinstance(safe_story_attr(story, "version", 1), int) else 1,
            "logline": safe_story_attr(story, "logline", ""),
            "synopsis": safe_story_attr(story, "synopsis", ""),
            "genre": safe_story_attr(story, "genre", ""),
            "target_audience": safe_story_attr(story, "target_audience", ""),
        }

        return ClipStudioSpec(
            timeline=timeline,
            tracks=tracks,
            assets=assets,
            settings=settings,
            metadata=metadata,
        )

    async def validate_clip_studio_spec(self, spec: ClipStudioSpec) -> list[str]:
        """Validate Clip Studio spec and return warnings."""
        warnings = []

        # Check that all beats have candidates
        video_track = next((t for t in spec.tracks if t.type == "video"), None)
        if video_track:
            for clip in video_track.clips:
                if clip.source is None:
                    warnings.append(f"Clip '{clip.name}' (beat {clip.metadata.get('beat_id')}) has no source media candidate")

        # Check duration bounds
        if spec.timeline.duration_seconds > 7200:  # 2 hours
            warnings.append(f"Total duration ({spec.timeline.duration_seconds:.0f}s) exceeds 2 hours")

        if spec.timeline.duration_seconds < 1:
            warnings.append("Total duration is less than 1 second")

        # Check required fields
        if not spec.metadata.get("story_id"):
            warnings.append("Missing story_id in metadata")

        if not spec.metadata.get("story_title"):
            warnings.append("Missing story_title in metadata")

        # Check tracks
        track_types = {t.type for t in spec.tracks}
        if "video" not in track_types:
            warnings.append("No video track found")
        if "caption" not in track_types:
            warnings.append("No caption track found")

        # Validate B-roll assets against timeline bounds (DEF-CLIP-007-002)
        broll_track = next((t for t in spec.tracks if t.type == "broll"), None)
        if broll_track:
            broll_assets = []
            for clip in broll_track.clips:
                broll_assets.append({
                    "start_time": clip.start_frame / spec.timeline.fps if spec.timeline.fps > 0 else 0,
                    "end_time": clip.end_frame / spec.timeline.fps if spec.timeline.fps > 0 else 0,
                    "asset_id": clip.metadata.get("asset_id") if clip.metadata else None,
                    "rights_verified": clip.metadata.get("rights_verified", False) if clip.metadata else False,
                })
            broll_validation = validate_broll_assets(broll_assets, spec.timeline.duration_seconds)
            if not broll_validation["valid"]:
                warnings.extend(broll_validation["errors"])
            warnings.extend(broll_validation["warnings"])

        return warnings

    async def export_story(
        self,
        story: Any,
        beats: list[Any],
        characters: list[Any],
        candidates: list[Any] | None = None,
        media_assets: dict[str, Any] | None = None,
    ) -> tuple[ClipStudioSpec, ExportMetadata]:
        """Main export method - returns spec and metadata."""

        spec = await self.build_clip_studio_spec(
            story=story,
            beats=beats,
            characters=characters,
            candidates=candidates,
            media_assets=media_assets,
        )

        warnings = await self.validate_clip_studio_spec(spec)

        # Build source references
        source_refs = {
            "beats": [str(b.id) for b in beats],
            "characters": [str(c.id) for c in characters],
            "candidates": [str(c.id) for c in (candidates or [])],
            "media_assets": list((media_assets or {}).keys()),
        }
        if story.template_id:
            source_refs["template"] = [str(story.template_id)]

        metadata = ExportMetadata(
            generated_at=datetime.now(UTC),
            source_story_id=str(story.id),
            source_story_title=story.title,
            source_story_version=story.version if hasattr(story, "version") else 1,
            source_references=source_refs,
            beat_count=len(beats),
            character_count=len(characters),
            candidate_count=len(candidates) if candidates else 0,
            total_duration_seconds=spec.timeline.duration_seconds,
            warnings=warnings,
        )

        return spec, metadata

    async def get_export_metadata(self, story: Any) -> ExportMetadata:
        """Get export metadata without building full spec."""
        # This would fetch beats, characters, etc. from DB
        # For now return minimal metadata
        return ExportMetadata(
            generated_at=datetime.now(UTC),
            source_story_id=str(story.id),
            source_story_title=story.title,
            source_story_version=story.version if hasattr(story, "version") else 1,
            source_references={},
            beat_count=0,
            character_count=0,
            candidate_count=0,
            total_duration_seconds=0,
        )

    async def get_supported_formats(self) -> list[str]:
        """Get list of supported export formats."""
        return ["clip_studio_json"]