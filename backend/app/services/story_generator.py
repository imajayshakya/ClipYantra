"""AI-STORY-STUDIO-FOUNDATION-v1: Story Generator Service."""

import hashlib
import json
import logging
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings
from app.db.models import (
    MediaAsset,
    ProcessingJob,
    SourceRecord,
    Story,
    StoryBeat,
    StoryCharacter,
    StoryGeneration,
    StoryTemplate,
    Transcript,
    TranscriptSegment,
)
from app.providers.base import (
    StoryGenerationCapability,
    StoryGenerationProvider,
    StoryGenerationRequest,
    StoryGenerationResponse,
)
from app.providers.registry import get_provider_registry
from app.repositories.story_repository import StoryRepository
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


# =========================================================================
# Pydantic schemas for structured output validation
# =========================================================================

class GeneratedCharacter(BaseModel):
    """Generated character schema."""
    name: str = Field(..., min_length=1, max_length=200)
    archetype: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    personality_traits: list[str] = Field(default_factory=list)
    backstory: str | None = Field(default=None, max_length=10000)
    goals: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    visual_references: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class GeneratedBeat(BaseModel):
    """Generated beat schema."""
    act_number: int = Field(..., ge=1, le=5)
    beat_number: int = Field(..., ge=1)
    title: str = Field(..., min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=5000)
    content_summary: str | None = Field(default=None, max_length=10000)
    estimated_duration_seconds: int | None = Field(default=None, ge=0)
    beat_type: str = Field(default="scene")
    characters: list[str] = Field(default_factory=list)
    location: str | None = Field(default=None, max_length=200)
    time_of_day: str | None = Field(default=None, max_length=50)
    metadata: dict[str, Any] = Field(default_factory=dict)


class GeneratedStorySpec(BaseModel):
    """Complete generated story specification."""
    characters: list[GeneratedCharacter] = Field(default_factory=list)
    beats: list[GeneratedBeat] = Field(default_factory=list)
    structure: dict[str, Any] = Field(default_factory=dict)
    logline: str | None = Field(default=None, max_length=500)
    synopsis: str | None = Field(default=None, max_length=5000)
    genre: str | None = Field(default=None, max_length=100)
    target_audience: str | None = Field(default=None, max_length=200)
    target_length_minutes: int | None = Field(default=None, ge=1)

    @property
    def act_count(self) -> int:
        if not self.beats:
            return 0
        return max(b.act_number for b in self.beats)

    @property
    def beat_count(self) -> int:
        return len(self.beats)

    def validate_structure(self) -> list[str]:
        """Validate story structure meets requirements. Returns list of errors."""
        errors = []
        
        # Check act count (3 acts expected)
        if self.act_count != 3:
            errors.append(f"Expected 3 acts, got {self.act_count}")
        
        # Check beat count (5-15 beats)
        if self.beat_count < 5 or self.beat_count > 15:
            errors.append(f"Beat count {self.beat_count} outside range 5-15")
        
        # Check each act has at least 1 beat
        for act in range(1, 4):
            act_beats = [b for b in self.beats if b.act_number == act]
            if not act_beats:
                errors.append(f"Act {act} has no beats")
        
        # Check beats are sequential within acts
        for act in range(1, 4):
            act_beats = sorted([b for b in self.beats if b.act_number == act], key=lambda b: b.beat_number)
            for i, beat in enumerate(act_beats, 1):
                if beat.beat_number != i:
                    errors.append(f"Act {act} beat numbers not sequential: expected {i}, got {beat.beat_number}")
        
        return errors


class GenerationContext(BaseModel):
    """Context assembled for story generation."""
    story: dict[str, Any]
    template: dict[str, Any] | None
    candidates: list[dict[str, Any]]
    transcript: dict[str, Any] | None
    keyframes: dict[str, list[dict[str, Any]]]
    characters: list[dict[str, Any]]
    media_assets: list[dict[str, Any]]


# =========================================================================
# Story Generator Implementation
# =========================================================================

class StoryGenerator:
    """Story generation service with prompt building, provider calls, validation, and persistence."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = StoryRepository(session)
        self.settings = get_settings()
        self._prompt_cache: dict[str, str] = {}
    
    # -------------------------------------------------------------------------
    # Context Assembly
    # -------------------------------------------------------------------------
    
    async def build_generation_context(
        self,
        story_id: UUID,
        template_id: UUID | None = None,
        candidate_media_asset_ids: list[UUID] | None = None,
        additional_context: dict[str, Any] | None = None,
    ) -> GenerationContext:
        """Assemble all context needed for story generation."""
        
        # Load story
        story = await self.repo.get_story_by_id(story_id)
        if not story:
            raise ValueError(f"Story {story_id} not found")
        
        # Load template
        template = None
        template_id_to_use = template_id or story.template_id
        if template_id_to_use:
            template_obj = await self.repo.get_template_by_id(template_id_to_use)
            if template_obj:
                template = {
                    "id": str(template_obj.id),
                    "name": template_obj.name,
                    "description": template_obj.description,
                    "category": template_obj.category,
                    "structure": template_obj.structure,
                    "default_characters": template_obj.default_characters,
                    "default_beats": template_obj.default_beats,
                }
        
        # Load candidates (media assets with transcripts and keyframes)
        candidates = []
        media_assets = []
        transcripts = {}
        keyframes = {}
        
        if candidate_media_asset_ids:
            for asset_id in candidate_media_asset_ids:
                # Load media asset
                result = await self.session.execute(
                    select(MediaAsset).where(MediaAsset.id == asset_id)
                )
                asset = result.scalar_one_or_none()
                if asset:
                    media_assets.append({
                        "id": str(asset.id),
                        "filename": asset.storage_key,
                        "duration_seconds": asset.duration_ms // 1000,
                        "width": asset.width,
                        "height": asset.height,
                        "mime_type": f"video/{asset.container}",
                    })
                    
                    # Load source record for transcript
                    source_result = await self.session.execute(
                        select(SourceRecord).where(SourceRecord.media_asset_id == asset_id)
                    )
                    source = source_result.scalar_one_or_none()
                    
                    if source:
                        # Load latest transcript
                        transcript_result = await self.session.execute(
                            select(Transcript)
                            .where(Transcript.source_id == source.id)
                            .order_by(Transcript.version.desc())
                            .limit(1)
                        )
                        transcript = transcript_result.scalar_one_or_none()
                        
                        if transcript:
                            # Load transcript segments
                            segments_result = await self.session.execute(
                                select(TranscriptSegment)
                                .where(TranscriptSegment.transcript_id == transcript.id)
                                .order_by(TranscriptSegment.start_ms)
                            )
                            segments = segments_result.scalars().all()
                            
                            transcripts[str(asset_id)] = {
                                "id": str(transcript.id),
                                "full_text": transcript.full_text,
                                "language": transcript.language,
                                "provider": transcript.provider,
                                "model": transcript.model,
                                "segments": [
                                    {
                                        "start_ms": s.start_ms,
                                        "end_ms": s.end_ms,
                                        "text": s.text,
                                        "speaker": s.speaker,
                                        "confidence": float(s.confidence) if s.confidence else None,
                                    }
                                    for s in segments
                                ],
                            }
                        
                        # Load keyframes for this source
                        # (Assuming keyframes are stored in scene detection results or similar)
                        # For now, we'll include empty keyframes - can be extended later
                        keyframes[str(asset_id)] = []
                    
                    candidates.append({
                        "media_asset_id": str(asset_id),
                        "source_id": str(source.id) if source else None,
                        "duration_seconds": asset.duration_ms // 1000,
                    })
        
        # Load existing characters
        characters = await self.repo.list_characters(story_id=story_id)
        character_list = [
            {
                "id": str(c.id),
                "name": c.name,
                "archetype": c.archetype,
                "description": c.description,
                "personality_traits": c.personality_traits,
                "backstory": c.backstory,
                "goals": c.goals,
                "conflicts": c.conflicts,
                "visual_references": c.visual_references,
                "metadata": c.metadata,
                "sort_order": c.sort_order,
            }
            for c in characters
        ]
        
        return GenerationContext(
            story={
                "id": str(story.id),
                "title": story.title,
                "status": story.status,
                "logline": story.logline,
                "synopsis": story.synopsis,
                "genre": story.genre,
                "target_audience": story.target_audience,
                "target_length_minutes": story.target_length_minutes,
                "story_metadata": story.story_metadata,
            },
            template=template,
            candidates=candidates,
            transcript=transcripts,
            keyframes=keyframes,
            characters=character_list,
            media_assets=media_assets,
        )
    
    # -------------------------------------------------------------------------
    # Prompt Building
    # -------------------------------------------------------------------------
    
    def _load_prompt_template(self, profile: str) -> str:
        """Load prompt template from file."""
        if profile in self._prompt_cache:
            return self._prompt_cache[profile]
        
        prompt_dir = Path(__file__).parent.parent / "prompts" / "story_generation"
        # Map content profiles to prompt files
        profile_map = {
            "educational": "educational_technical.txt",
            "technical": "educational_technical.txt",
            "entertainment": "entertainment_funny.txt",
            "funny": "entertainment_funny.txt",
            "gaming": "gaming.txt",
            "podcast": "podcast_interview.txt",
            "interview": "podcast_interview.txt",
        }
        
        prompt_file = prompt_dir / profile_map.get(profile, "base.txt")
        
        if not prompt_file.exists():
            prompt_file = prompt_dir / "base.txt"
        
        content = prompt_file.read_text(encoding="utf-8")
        self._prompt_cache[profile] = content
        return content
    
    def build_prompt(
        self,
        context: GenerationContext,
        generation_type: str = "full",
        custom_instructions: str | None = None,
    ) -> str:
        """Build the complete prompt for story generation."""
        
        # Get base template
        profile = context.story.get("content_profile", "general")
        template = self._load_prompt_template(profile)
        
        # Build context sections
        context_sections = []
        
        # Story info
        story = context.story
        context_sections.append(f"## Story\n")
        context_sections.append(f"- Title: {story['title']}")
        if story.get("description"):
            context_sections.append(f"- Description: {story['description']}")
        if story.get("logline"):
            context_sections.append(f"- Logline: {story['logline']}")
        if story.get("synopsis"):
            context_sections.append(f"- Synopsis: {story['synopsis']}")
        if story.get("genre"):
            context_sections.append(f"- Genre: {story['genre']}")
        if story.get("target_audience"):
            context_sections.append(f"- Target Audience: {story['target_audience']}")
        if story.get("target_length_minutes"):
            context_sections.append(f"- Target Length: {story['target_length_minutes']} minutes")
        context_sections.append(f"- Content Profile: {story['content_profile']}")
        
        # Template info
        if context.template:
            tmpl = context.template
            context_sections.append(f"\n## Template\n")
            context_sections.append(f"- Name: {tmpl['name']}")
            if tmpl.get("description"):
                context_sections.append(f"- Description: {tmpl['description']}")
            if tmpl.get("category"):
                context_sections.append(f"- Category: {tmpl['category']}")
            if tmpl.get("structure"):
                context_sections.append(f"- Structure: {json.dumps(tmpl['structure'], indent=2)}")
            if tmpl.get("default_characters"):
                context_sections.append(f"- Default Characters: {json.dumps(tmpl['default_characters'], indent=2)}")
            if tmpl.get("default_beats"):
                context_sections.append(f"- Default Beats: {json.dumps(tmpl['default_beats'], indent=2)}")
        
        # Candidates / Media Assets
        if context.candidates:
            context_sections.append(f"\n## Source Media ({len(context.candidates)} candidates)\n")
            for i, cand in enumerate(context.candidates):
                context_sections.append(f"### Candidate {i+1}")
                context_sections.append(f"- Media Asset ID: {cand['media_asset_id']}")
                if cand.get("duration_seconds"):
                    context_sections.append(f"- Duration: {cand['duration_seconds']} seconds")
                
                # Transcript
                transcript = context.transcript.get(cand['media_asset_id']) if context.transcript else None
                if transcript:
                    context_sections.append(f"- Transcript ({transcript['language']}):")
                    context_sections.append(f"  ```\n{transcript['full_text'][:5000]}\n  ```")
                    if len(transcript['full_text']) > 5000:
                        context_sections.append(f"  [Truncated - full length: {len(transcript['full_text'])} chars]")
                
                # Keyframes
                kf = context.keyframes.get(cand['media_asset_id'], []) if context.keyframes else []
                if kf:
                    context_sections.append(f"- Keyframes: {len(kf)} frames available")
        
        # Existing characters
        if context.characters:
            context_sections.append(f"\n## Existing Characters ({len(context.characters)})\n")
            for char in context.characters:
                context_sections.append(f"- {char['name']}")
                if char.get("archetype"):
                    context_sections.append(f"  Archetype: {char['archetype']}")
                if char.get("description"):
                    context_sections.append(f"  Description: {char['description']}")
                if char.get("personality_traits"):
                    context_sections.append(f"  Traits: {', '.join(char['personality_traits'])}")
        
        # Generation type specific instructions
        context_sections.append(f"\n## Generation Task\n")
        context_sections.append(f"Generate a complete story specification with:")
        context_sections.append(f"- Characters: 3-8 well-developed characters")
        context_sections.append(f"- Beats: 5-15 beats across 3 acts")
        context_sections.append(f"- Each beat linked to source material where applicable")
        context_sections.append(f"- Structured output matching the JSON schema provided")
        
        if custom_instructions:
            context_sections.append(f"\n## Custom Instructions\n{custom_instructions}")
        
        # Output format
        context_sections.append(f"\n## Output Format\n")
        context_sections.append(f"Return a JSON object matching this schema:")
        context_sections.append(f"```json")
        context_sections.append(f"{GeneratedStorySpec.model_json_schema()}")
        context_sections.append(f"```")
        
        # Replace template placeholders
        full_context = "\n".join(context_sections)
        prompt = template.replace("{context}", full_context)
        prompt = prompt.replace("{genre}", story.get("genre", "general"))
        prompt = prompt.replace("{target_audience}", story.get("target_audience", "general audience"))
        prompt = prompt.replace("{target_length_minutes}", str(story.get("target_length_minutes", 10)))
        prompt = prompt.replace("{logline}", story.get("logline", ""))
        prompt = prompt.replace("{synopsis}", story.get("synopsis", ""))
        prompt = prompt.replace("{additional_context}", json.dumps({}, indent=2))
        prompt = prompt.replace("{output_format}", "JSON matching GeneratedStorySpec schema")
        
        return prompt
    
    # -------------------------------------------------------------------------
    # Provider Integration
    # -------------------------------------------------------------------------
    
    async def call_provider(
        self,
        prompt: str,
        provider_id: str | None = None,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> StoryGenerationResponse:
        """Call the story generation provider."""
        
        registry = get_provider_registry()
        
        # Get provider - need to check if it supports story_generation capability
        # For now, use the evaluation registry and adapt
        try:
            # Try to get a provider that supports story generation
            provider = registry.get(provider_id)
        except ValueError:
            # Fall back to default
            provider = registry.get(self.settings.story_generation_default_provider)
        
        # Build request
        request = StoryGenerationRequest(
            generation_type="full",
            prompt=prompt,
            context={},
            story_metadata={},
            existing_content={},
        )
        
        # Call provider
        response = await provider.generate(request)
        return response
    
    # -------------------------------------------------------------------------
    # Output Validation
    # -------------------------------------------------------------------------
    
    def validate_generation_output(
        self,
        raw_output: str,
        context: GenerationContext,
    ) -> GeneratedStorySpec:
        """Validate and parse the generation output against the schema."""
        
        # Try to parse JSON from the response
        parsed = None
        try:
            # Try direct JSON parse
            parsed = json.loads(raw_output)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            # Use greedy match with DOTALL to capture the entire JSON object including newlines
            json_match = re.search(r'```(?:json)?\s*(\{.*\})\s*```', raw_output, re.DOTALL)
            if json_match:
                try:
                    parsed = json.loads(json_match.group(1))
                except json.JSONDecodeError:
                    pass
        
        if not parsed:
            raise ValueError("Failed to parse JSON from provider output")
        
        # Validate against schema
        try:
            spec = GeneratedStorySpec.model_validate(parsed)
        except ValidationError as e:
            raise ValueError(f"Output validation failed: {e}")
        
        # Additional structural validation
        errors = spec.validate_structure()
        if errors:
            raise ValueError(f"Structure validation failed: {'; '.join(errors)}")
        
        # Evidence grounding: check beats reference candidates
        if context.candidates and spec.beats:
            candidate_ids = {c["media_asset_id"] for c in context.candidates}
            # For now, just warn - full grounding check would need more sophisticated linking
            pass
        
        return spec
    
    # -------------------------------------------------------------------------
    # Persistence
    # -------------------------------------------------------------------------
    
    async def persist_generation(
        self,
        story_id: UUID,
        spec: GeneratedStorySpec,
        generation_record: StoryGeneration,
        provider: str,
        model: str,
    ) -> tuple[list[StoryCharacter], list[StoryBeat]]:
        """Persist generated characters and beats to database."""
        
        # Clear existing characters and beats for this generation (if regenerating)
        await self.repo.delete_characters_by_story(story_id)
        await self.repo.delete_beats_by_story(story_id)
        
        # Create characters
        characters = []
        for i, char_spec in enumerate(spec.characters):
            # Map generated fields to model fields
            traits = {
                "personality_traits": char_spec.personality_traits,
                "backstory": char_spec.backstory,
                "goals": char_spec.goals,
                "conflicts": char_spec.conflicts,
                "visual_references": char_spec.visual_references,
            }
            char = await self.repo.create_character(
                story_id=story_id,
                name=char_spec.name,
                role=char_spec.archetype or "supporting",
                description=char_spec.description,
                traits=traits,
                metadata=char_spec.metadata,
            )
            characters.append(char)
        
        # Create beats
        beats = []
        for i, beat_spec in enumerate(spec.beats):
            beat = await self.repo.create_beat(
                story_id=story_id,
                position=i,
                beat_type=beat_spec.beat_type,
                title=beat_spec.title,
                description=beat_spec.description,
                content=beat_spec.content_summary,
                characters=beat_spec.characters,
                location=beat_spec.location,
                time_of_day=beat_spec.time_of_day,
                duration_estimate_minutes=(
                    beat_spec.estimated_duration_seconds // 60 
                    if beat_spec.estimated_duration_seconds else None
                ),
                metadata={
                    **beat_spec.metadata,
                    "act_number": beat_spec.act_number,
                    "beat_number": beat_spec.beat_number,
                },
            )
            beats.append(beat)
        
        # Update story with generated metadata
        await self.repo.update_story(
            story_id,
            logline=spec.logline,
            synopsis=spec.synopsis,
            genre=spec.genre,
            target_audience=spec.target_audience,
            target_length_minutes=spec.target_length_minutes,
            story_metadata={
                **spec.structure,
                "generated_act_count": spec.act_count,
                "generated_beat_count": spec.beat_count,
            },
        )
        
        # Update generation record
        generation_record.parsed_output = spec.model_dump()
        generation_record.status = "completed"
        generation_record.completed_at = datetime.now(UTC)
        generation_record.tokens_input = 0  # Would come from provider response
        generation_record.tokens_output = 0
        generation_record.cost_estimate_usd = 0.0
        generation_record.latency_ms = 0
        
        await self.session.commit()
        
        return characters, beats
    
    # -------------------------------------------------------------------------
    # Main Orchestration
    # -------------------------------------------------------------------------
    
    async def generate_story(
        self,
        story_id: UUID,
        template_id: UUID | None = None,
        candidate_media_asset_ids: list[UUID] | None = None,
        provider: str | None = None,
        model: str | None = None,
        custom_instructions: str | None = None,
        additional_context: dict[str, Any] | None = None,
    ) -> StoryGeneration:
        """Main orchestration method for story generation."""
        
        provider = provider or self.settings.story_generation_default_provider
        model = model or self.settings.story_generation_default_model
        
        # Create generation record
        generation = await self.repo.create_generation(
            story_id=story_id,
            generation_type="full_story",
            prompt="",  # Will be filled after building
            provider=provider,
            model=model,
            status="running",
        )
        
        try:
            # Build context
            context = await self.build_generation_context(
                story_id=story_id,
                template_id=template_id,
                candidate_media_asset_ids=candidate_media_asset_ids,
                additional_context=additional_context,
            )
            
            # Build prompt
            prompt = self.build_prompt(
                context=context,
                generation_type="full",
                custom_instructions=custom_instructions,
            )
            
            # Update generation with prompt
            generation.prompt = prompt
            await self.session.flush()
            
            # Call provider
            response = await self.call_provider(
                prompt=prompt,
                provider_id=provider,
                model=model,
                temperature=self.settings.story_generation_temperature,
                max_tokens=self.settings.story_generation_max_tokens,
            )
            
            # Validate output
            spec = self.validate_generation_output(response.content, context)
            
            # Persist
            await self.persist_generation(
                story_id=story_id,
                spec=spec,
                generation_record=generation,
                provider=provider,
                model=model,
            )
            
            # Update story status
            await self.repo.update_story(story_id, status="review")
            
            return generation
            
        except Exception as e:
            logger.error(f"Story generation failed for {story_id}: {e}")
            generation.status = "failed"
            generation.error = {"message": str(e), "type": type(e).__name__}
            generation.completed_at = datetime.now(UTC)
            await self.session.commit()
            raise


# =========================================================================
# Convenience function for Celery task
# =========================================================================

async def generate_story_task(
    session: AsyncSession,
    story_id: str,
    template_id: str | None = None,
    candidate_media_asset_ids: list[str] | None = None,
    provider: str | None = None,
    model: str | None = None,
    custom_instructions: str | None = None,
    additional_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Async function to run story generation (for Celery task)."""
    generator = StoryGenerator(session)
    
    result = await generator.generate_story(
        story_id=UUID(story_id),
        template_id=UUID(template_id) if template_id else None,
        candidate_media_asset_ids=[UUID(x) for x in candidate_media_asset_ids] if candidate_media_asset_ids else None,
        provider=provider,
        model=model,
        custom_instructions=custom_instructions,
        additional_context=additional_context,
    )
    
    return {
        "generation_id": str(result.id),
        "story_id": story_id,
        "status": result.status,
        "beats_created": len(result.parsed_output.get("beats", [])) if result.parsed_output else 0,
        "characters_created": len(result.parsed_output.get("characters", [])) if result.parsed_output else 0,
    }