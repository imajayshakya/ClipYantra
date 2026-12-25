"""AI-STORY-STUDIO-FOUNDATION-v1: Story Generation Worker (Full Implementation)."""

import asyncio
import hashlib
import json
import logging
import os
import re
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from celery import Celery
from celery.exceptions import MaxRetriesExceededError
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.db.base import Base
from app.db.models import (
    MediaAsset,
    ProcessingJob,
    SourceRecord,
    Story,
    StoryBeat,
    StoryGeneration,
    StoryTemplate,
    Transcript,
)
from app.providers.base import StoryGenerationRequest
from app.providers.registry import get_provider_registry
from app.repositories.story_repository import StoryRepository
from app.services.story_generator import generate_story_task as run_generation

logger = logging.getLogger(__name__)

settings = get_settings()

# Celery app for story generation tasks
celery_app = Celery(
    "story_generation",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max
    task_soft_time_limit=3300,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

# Database setup for Celery tasks (lazy initialization for testing)
engine = None
async_session_maker = None


def _get_async_session_maker():
    """Lazy initialization of async session maker."""
    global engine, async_session_maker
    if async_session_maker is None:
        db_url = str(settings.database_url).replace("postgresql://", "postgresql+asyncpg://")
        engine = create_async_engine(db_url)
        async_session_maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    return async_session_maker

# Task stages for progress tracking
STAGES = [
    "load_context",
    "generate_spec",
    "validate_output",
    "persist_results",
]

# Lease configuration
LEASE_DURATION_MINUTES = 10
MAX_ATTEMPTS = 3


def compute_identity_hash(
    story_id: str,
    template_id: str | None,
    candidate_media_asset_ids: list[str] | None,
    provider: str | None,
    model: str | None,
    prompt_version: str = "1.0",
) -> str:
    """Compute deterministic identity hash for idempotency."""
    data = {
        "story_id": story_id,
        "template_id": template_id,
        "candidate_media_asset_ids": sorted(candidate_media_asset_ids) if candidate_media_asset_ids else [],
        "provider": provider or settings.story_generation_default_provider,
        "model": model or settings.story_generation_default_model,
        "prompt_version": prompt_version,
    }
    serialized = json.dumps(data, sort_keys=True)
    return hashlib.sha256(serialized.encode()).hexdigest()[:64]


async def get_or_create_job(
    session: AsyncSession,
    story_id: str,
    template_id: str | None,
    candidate_media_asset_ids: list[str] | None,
    provider: str | None,
    model: str | None,
    user_id: str | None = None,
) -> tuple[ProcessingJob, bool]:
    """Get existing job or create new one with idempotency check."""
    
    identity_hash = compute_identity_hash(
        story_id, template_id, candidate_media_asset_ids, provider, model
    )
    
    # Try to find existing job
    result = await session.execute(
        select(ProcessingJob).where(
            ProcessingJob.job_kind == "story_generation",
            ProcessingJob.identity_hash == identity_hash,
        )
    )
    existing_job = result.scalar_one_or_none()
    
    if existing_job:
        # Check if job is already completed or running
        if existing_job.status in ("completed", "running"):
            return existing_job, False  # Not newly created
        # If failed/queued, we can retry
        if existing_job.attempt_count >= MAX_ATTEMPTS:
            raise ValueError(f"Max attempts ({MAX_ATTEMPTS}) exceeded for job {existing_job.id}")
        return existing_job, False
    
    # Create new job
    story_result = await session.execute(select(Story).where(Story.id == story_id))
    story = story_result.scalar_one_or_none()
    if not story:
        raise ValueError(f"Story {story_id} not found")
    
    job = ProcessingJob(
        workspace_id=story.workspace_id,
        submitted_by_user_id=user_id,
        job_kind="story_generation",
        identity_hash=identity_hash,
        source_video_id=None,
        status="queued",
        priority=0,
        attempt_count=0,
        current_stage=None,
        progress_percent=0,
    )
    session.add(job)
    await session.flush()
    await session.refresh(job)
    
    return job, True


async def acquire_lease(session: AsyncSession, job_id: str, worker_id: str) -> bool:
    """Try to acquire lease on job. Returns True if acquired."""
    lease_until = datetime.now(UTC) + timedelta(minutes=LEASE_DURATION_MINUTES)
    
    result = await session.execute(
        update(ProcessingJob)
        .where(
            ProcessingJob.id == job_id,
            ProcessingJob.lease_owner.is_(None) | (ProcessingJob.lease_until < datetime.now(UTC)),
        )
        .values(lease_owner=worker_id, lease_until=lease_until, status="running")
        .returning(ProcessingJob.id)
    )
    acquired = result.scalar_one_or_none()
    
    if acquired:
        await session.commit()
        return True
    
    # Check if we already own the lease
    job_result = await session.execute(
        select(ProcessingJob).where(ProcessingJob.id == job_id)
    )
    job = job_result.scalar_one_or_none()
    if job and job.lease_owner == worker_id and job.lease_until > datetime.now(UTC):
        # Extend lease
        await session.execute(
            update(ProcessingJob)
            .where(ProcessingJob.id == job_id)
            .values(lease_until=lease_until)
        )
        await session.commit()
        return True
    
    return False


async def release_lease(session: AsyncSession, job_id: str, worker_id: str):
    """Release lease on job."""
    await session.execute(
        update(ProcessingJob)
        .where(ProcessingJob.id == job_id, ProcessingJob.lease_owner == worker_id)
        .values(lease_owner=None, lease_until=None)
    )
    await session.commit()


async def update_job_progress(
    session: AsyncSession,
    job_id: str,
    stage: str | None = None,
    progress: int | None = None,
    status: str | None = None,
    error: dict | None = None,
):
    """Update job progress."""
    values = {}
    if stage:
        values["current_stage"] = stage
    if progress is not None:
        values["progress_percent"] = progress
    if status:
        values["status"] = status
        if status == "running" and not values.get("current_stage"):
            values["current_stage"] = STAGES[0] if STAGES else "running"
        if status == "completed":
            values["completed_at"] = datetime.now(UTC)
        if status == "failed":
            values["completed_at"] = datetime.now(UTC)
    if error is not None:
        values["error"] = error
    
    if values:
        await session.execute(
            update(ProcessingJob).where(ProcessingJob.id == job_id).values(**values)
        )
        await session.commit()


async def create_generation_record(
    session: AsyncSession,
    job_id: str,
    story_id: str,
    provider: str,
    model: str,
) -> StoryGeneration:
    """Create StoryGeneration record linked to job."""
    generation = StoryGeneration(
        story_id=story_id,
        job_id=job_id,
        generation_type="full_story",
        prompt="",  # Will be updated
        provider=provider,
        model=model,
        status="pending",
    )
    session.add(generation)
    await session.flush()
    await session.refresh(generation)
    return generation


def build_celery_context(kwargs: dict) -> dict:
    """Build context dict for generation from task kwargs."""
    return {
        "template_id": kwargs.get("template_id"),
        "candidate_media_asset_ids": kwargs.get("candidate_media_asset_ids"),
        "provider": kwargs.get("provider"),
        "model": kwargs.get("model"),
        "custom_instructions": kwargs.get("custom_instructions"),
        "additional_context": kwargs.get("additional_context"),
    }


@celery_app.task(bind=True, max_retries=MAX_ATTEMPTS, default_retry_delay=60, name="story_generation")
def story_generation_task(
    self,
    story_id: str,
    template_id: str | None = None,
    candidate_media_asset_ids: list[str] | None = None,
    provider: str | None = None,
    model: str | None = None,
    custom_instructions: str | None = None,
    additional_context: dict[str, Any] | None = None,
    user_id: str | None = None,
) -> dict[str, Any]:
    """
    Main Celery task for story generation with stages, checkpoints, and lease management.
    
    Stages:
    1. load_context - Load story, template, candidates, transcripts, keyframes
    2. generate_spec - Call provider to generate story specification
    3. validate_output - Validate output against schema and structure rules
    4. persist_results - Save characters, beats, update story
    
    Features:
    - Lease management (10 min, max 3 attempts)
    - Idempotency via identity hash
    - Checkpointing at each stage
    - Progress updates for SSE polling
    """
    
    worker_id = f"worker-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    
    async def _run():
        async with _get_async_session_maker()() as session:
            try:
                # Get or create job with idempotency
                job, is_new = await get_or_create_job(
                    session=session,
                    story_id=story_id,
                    template_id=template_id,
                    candidate_media_asset_ids=candidate_media_asset_ids,
                    provider=provider,
                    model=model,
                    user_id=user_id,
                )
                
                job_id = str(job.id)
                
                # If job already completed, return existing result
                if not is_new and job.status == "completed":
                    # Get generation record
                    gen_result = await session.execute(
                        select(StoryGeneration).where(StoryGeneration.job_id == job_id)
                    )
                    generation = gen_result.scalar_one_or_none()
                    if generation and generation.status == "completed":
                        return {
                            "job_id": job_id,
                            "status": "completed",
                            "generation_id": str(generation.id) if generation else None,
                            "message": "Job already completed (idempotent)",
                        }
                
                # Acquire lease
                if not await acquire_lease(session, job_id, worker_id):
                    raise RuntimeError("Could not acquire lease - job may be running elsewhere")
                
                try:
                    # Update job as running
                    await update_job_progress(
                        session, job_id, 
                        stage=STAGES[0], 
                        progress=10, 
                        status="running"
                    )
                    
                    # Create or get generation record
                    gen_result = await session.execute(
                        select(StoryGeneration).where(StoryGeneration.job_id == job_id)
                    )
                    generation = gen_result.scalar_one_or_none()
                    
                    if not generation:
                        generation = await create_generation_record(
                            session, job_id, story_id,
                            provider or settings.story_generation_default_provider,
                            model or settings.story_generation_default_model,
                        )
                    
                    # Stage 1: Load Context
                    await update_job_progress(session, job_id, stage="load_context", progress=20)
                    
                    # Stage 2: Generate Spec
                    await update_job_progress(session, job_id, stage="generate_spec", progress=40)
                    
                    # Run the actual generation
                    result = await run_generation(
                        session=session,
                        story_id=story_id,
                        template_id=template_id,
                        candidate_media_asset_ids=candidate_media_asset_ids,
                        provider=provider,
                        model=model,
                        custom_instructions=custom_instructions,
                        additional_context=additional_context,
                    )
                    
                    # Stage 3: Validate Output (done in run_generation)
                    await update_job_progress(session, job_id, stage="validate_output", progress=70)
                    
                    # Stage 4: Persist Results (done in run_generation)
                    await update_job_progress(session, job_id, stage="persist_results", progress=90)
                    
                    # Finalize
                    await update_job_progress(
                        session, job_id, 
                        stage="completed", 
                        progress=100, 
                        status="completed"
                    )
                    
                    return {
                        "job_id": job_id,
                        "status": "completed",
                        "generation_id": result["generation_id"],
                        "beats_created": result["beats_created"],
                        "characters_created": result["characters_created"],
                    }
                    
                except Exception as e:
                    logger.error(f"Story generation failed for job {job_id}: {e}")
                    
                    # Update job as failed
                    await update_job_progress(
                        session, job_id,
                        status="failed",
                        error={"message": str(e), "type": type(e).__name__}
                    )
                    
                    # Increment attempt count
                    await session.execute(
                        update(ProcessingJob)
                        .where(ProcessingJob.id == job_id)
                        .values(attempt_count=ProcessingJob.attempt_count + 1)
                    )
                    await session.commit()
                    
                    # Check if we should retry
                    job_result = await session.execute(
                        select(ProcessingJob).where(ProcessingJob.id == job_id)
                    )
                    job = job_result.scalar_one()
                    
                    if job.attempt_count < MAX_ATTEMPTS:
                        # Release lease and retry
                        await release_lease(session, job_id, worker_id)
                        raise self.retry(exc=e, countdown=60 * job.attempt_count)
                    else:
                        # Max attempts reached
                        raise
                        
                finally:
                    # Always release lease
                    await release_lease(session, job_id, worker_id)
                    
            except Exception as e:
                logger.error(f"Task error for story {story_id}: {e}")
                raise
    
    # Run async function
    try:
        return asyncio.run(_run())
    except MaxRetriesExceededError:
        return {
            "job_id": str(story_id),
            "status": "failed",
            "error": "Max retries exceeded",
        }
    except Exception as e:
        return {
            "job_id": str(story_id),
            "status": "failed",
            "error": str(e),
        }


# Keep old task names for backward compatibility (they now delegate to main task)
@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def generate_story_outline_task(self, **kwargs):
    """Backward compatibility - delegates to main task."""
    return story_generation_task.delay(**kwargs)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def generate_story_beats_task(self, **kwargs):
    """Backward compatibility - delegates to main task."""
    return story_generation_task.delay(**kwargs)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def generate_story_characters_task(self, **kwargs):
    """Backward compatibility - delegates to main task."""
    return story_generation_task.delay(**kwargs)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def generate_full_story_task(self, **kwargs):
    """Backward compatibility - delegates to main task."""
    return story_generation_task.delay(**kwargs)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def refine_beat_task(self, beat_id: str, instructions: str, **kwargs):
    """Beat refinement task - regenerates a single beat using custom instructions.

    Loads the existing beat, builds a context-aware refinement prompt, calls the
    provider, validates the output, and updates the beat record.
    """
    worker_id = f"worker-{os.getpid()}-{uuid.uuid4().hex[:8]}"

    async def _run():
        async with _get_async_session_maker()() as session:
            try:
                repo = StoryRepository(session)

                # Load existing beat
                beat = await repo.get_beat_by_id(beat_id)
                if beat is None:
                    raise ValueError(f"Beat {beat_id} not found")

                story_id = str(beat.story_id)

                # Load story for context
                story = await repo.get_story_by_id(story_id)
                if story is None:
                    raise ValueError(f"Story {story_id} not found")

                # Build refinement prompt context
                context = {
                    "story": {
                        "id": str(story.id),
                        "title": story.title,
                        "genre": story.genre,
                        "logline": story.logline,
                        "synopsis": story.synopsis,
                        "target_audience": story.target_audience,
                    },
                    "beat": {
                        "id": str(beat.id),
                        "title": beat.title,
                        "description": beat.description,
                        "content_summary": beat.content_summary,
                        "estimated_duration_seconds": beat.estimated_duration_seconds,
                        "beat_type": beat.beat_type,
                    },
                    "instructions": instructions,
                }

                # Build refinement prompt
                prompt = f"""You are refining a story beat for the story "{story.title}".

Current Beat:
- Title: {beat.title}
- Description: {beat.description or 'N/A'}
- Content Summary: {beat.content_summary or 'N/A'}
- Beat Type: {beat.beat_type}
- Duration Estimate: {beat.estimated_duration_seconds or 'N/A'} seconds

Refinement Instructions:
{instructions}

Story Context:
- Genre: {story.genre or 'general'}
- Logline: {story.logline or 'N/A'}
- Target Audience: {story.target_audience or 'N/A'}

Please rewrite the beat according to the refinement instructions above. Return a JSON object with:
- "title": the revised beat title
- "description": the revised beat description
- "content_summary": the revised content summary
- "beat_type": the beat type (e.g., "scene", "transition", "climax")
- "estimated_duration_seconds": estimated duration in seconds
- "location": location if applicable
- "time_of_day": time of day if applicable

Return ONLY valid JSON, no markdown code blocks or additional text."""

                # Call provider
                registry = get_provider_registry()
                try:
                    provider = registry.get(settings.story_generation_default_provider)
                except ValueError:
                    provider = registry.get(settings.story_generation_default_model)

                request = StoryGenerationRequest(
                    generation_type="refine",
                    prompt=prompt,
                    context=context,
                    story_metadata={"story_id": story_id, "beat_id": beat_id},
                    existing_content={
                        "title": beat.title,
                        "description": beat.description,
                        "content_summary": beat.content_summary,
                    },
                )

                response = await provider.generate(request)

                # Parse response
                parsed = None
                try:
                    parsed = json.loads(response.content)
                except json.JSONDecodeError:
                    json_match = re.search(r'```(?:json)?\s*(\{.*\})\s*```', response.content, re.DOTALL)
                    if json_match:
                        try:
                            parsed = json.loads(json_match.group(1))
                        except json.JSONDecodeError:
                            pass

                if not parsed:
                    raise ValueError("Failed to parse JSON from provider output")

                # Update beat
                update_data = {}
                if parsed.get("title"):
                    update_data["title"] = parsed["title"]
                if parsed.get("description"):
                    update_data["description"] = parsed["description"]
                if parsed.get("content_summary"):
                    update_data["content_summary"] = parsed["content_summary"]
                if parsed.get("beat_type"):
                    update_data["beat_type"] = parsed["beat_type"]
                if parsed.get("estimated_duration_seconds"):
                    update_data["estimated_duration_seconds"] = parsed["estimated_duration_seconds"]

                if update_data:
                    beat = await repo.update_beat(beat_id, **update_data)

                await session.commit()

                return {
                    "beat_id": beat_id,
                    "status": "completed",
                    "message": "Beat refined successfully",
                    "updated_fields": list(update_data.keys()),
                }

            except Exception as e:
                logger.error(f"Beat refinement failed for beat {beat_id}: {e}")
                await session.execute(
                    update(ProcessingJob)
                    .where(ProcessingJob.id == str(beat_id))
                    .values(attempt_count=ProcessingJob.attempt_count + 1)
                )
                await session.commit()
                raise

    # Run async function
    try:
        return asyncio.run(_run())
    except Exception as e:
        return {
            "beat_id": beat_id,
            "status": "failed",
            "error": str(e),
        }


# Task routing
celery_app.conf.task_routes = {
    "app.workers.story_generation_job.story_generation_task": {"queue": "story_generation"},
    "app.workers.story_generation_job.generate_story_outline_task": {"queue": "story_generation"},
    "app.workers.story_generation_job.generate_story_beats_task": {"queue": "story_generation"},
    "app.workers.story_generation_job.generate_story_characters_task": {"queue": "story_generation"},
    "app.workers.story_generation_job.generate_full_story_task": {"queue": "story_generation"},
    "app.workers.story_generation_job.refine_beat_task": {"queue": "story_generation"},
}