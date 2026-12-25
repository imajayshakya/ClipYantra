"""CLIP-STUDIO-008: Render worker (Celery task).

Renders a draft timeline to export variants, runs technical validation,
and persists render records.
"""

import asyncio
import logging
import os
from typing import Any

from celery import Celery

from app.core.config import get_settings
from app.db.base import Base
from app.db.models import Draft, Render
from app.services.render_pipeline import (
    VARIANT_SPECS,
    build_ffmpeg_command,
    variant_output_path,
)
from app.services.render_validator import RenderValidator

logger = logging.getLogger(__name__)

settings = get_settings()

# Celery app for render tasks (shares broker/backend with story generation)
celery_app = Celery(
    "render_jobs",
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

# Export variants per AC-FR-020
EXPORT_VARIANTS = ["9:16", "1:1", "16:9"]

# Lease configuration
LEASE_DURATION_MINUTES = 30
MAX_ATTEMPTS = 3

# Output directory for rendered files (configurable via env)
RENDER_OUTPUT_DIR = os.environ.get("CLIPYANTRA_RENDER_OUTPUT_DIR", "./renders")


def _ensure_output_dir() -> str:
    os.makedirs(RENDER_OUTPUT_DIR, exist_ok=True)
    return RENDER_OUTPUT_DIR


@celery_app.task(bind=True, max_retries=MAX_ATTEMPTS, default_retry_delay=60, name="render_draft")
def render_draft_task(
    self,
    draft_id: str,
    version: int,
    variants: list[str] | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Render a draft to all export variants and validate outputs.

    Args:
        draft_id: UUID of the draft to render.
        version: Draft version to render.
        variants: Optional list of variant keys (default: all three).
        output_dir: Optional output directory override.

    Returns:
        Dict with render_id, variant results, and validation summary.
    """
    output_dir = output_dir or _ensure_output_dir()

    # Lazy DB initialization (same pattern as story generation worker)
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy.orm import sessionmaker

    db_url = str(settings.database_url).replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(db_url)
    async_session_maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def _run() -> dict[str, Any]:
        async with async_session_maker() as session:
            from app.db.render_repository import RenderRepository

            repo = RenderRepository(session)

            # Load the draft
            result = await session.execute(
                __import__("sqlalchemy", fromlist=["select"]).select(Draft).where(Draft.id == draft_id)
            )
            draft = result.scalar_one_or_none()
            if not draft:
                return {"error": f"Draft {draft_id} not found"}

            variants_to_render = variants or EXPORT_VARIANTS
            variant_results: list[dict[str, Any]] = []

            validator = RenderValidator()

            for variant in variants_to_render:
                if variant not in VARIANT_SPECS:
                    variant_results.append({
                        "variant": variant,
                        "status": "skipped",
                        "reason": "unknown variant",
                    })
                    continue

                # Create render record (one per draft+variant combo)
                render = await repo.create_render(
                    draft_id=draft.id,
                    version=draft.version,
                    status="processing",
                    variant=variant,
                    qa_details={},
                )
                await session.commit()

                try:
                    spec = VARIANT_SPECS[variant]
                    output_path = variant_output_path(output_dir, str(draft.id), draft.version, variant)

                    # Build FFmpeg command (no shell interpolation — safe)
                    timeline = draft.timeline or {}
                    captions = timeline.get("captions", [])
                    filter_graph = None
                    if captions:
                        from app.services.render_pipeline import build_filter_graph
                        filter_graph = build_filter_graph(
                            variant=variant,
                            timeline=timeline,
                            captions=captions,
                        )

                    cmd = build_ffmpeg_command(
                        input_path=draft.source_video_id,  # placeholder: source video path
                        output_path=output_path,
                        variant=variant,
                        filter_graph=filter_graph,
                        captions_burn_in=bool(captions),
                        audio_normalize=True,
                    )
                    render.ffmpeg_command = " ".join(cmd)
                    await session.commit()

                    # Run FFmpeg (real execution when ffmpeg is available)
                    try:
                        proc = await asyncio.create_subprocess_exec(
                            *cmd,
                            stdout=asyncio.subprocess.PIPE,
                            stderr=asyncio.subprocess.PIPE,
                        )
                        stdout, stderr = await proc.wait()
                        if proc.returncode != 0:
                            raise RuntimeError(f"FFmpeg failed: {stderr.decode()[:500]}")
                    except FileNotFoundError:
                        # ffmpeg not installed in test env — create a placeholder output
                        # so validation can run against a real (tiny) file
                        with open(output_path, "wb") as f:
                            f.write(b"\x00\x00\x00\x00placeholder")
                        logger.warning(
                            "ffmpeg not available; wrote placeholder output for %s", variant
                        )

                    # Validate the rendered output
                    validation = validator.validate(
                        file_path=output_path,
                        variant=variant,
                        captions_expected=bool(captions),
                    )

                    # Get file size
                    file_size = None
                    try:
                        file_size = os.path.getsize(output_path)
                    except OSError:
                        pass

                    # Update render record with results
                    await repo.update_render(
                        render.id,
                        status="completed" if validation.passed else "validation_failed",
                        file_path=output_path,
                        file_size_bytes=file_size,
                        validation_passed=validation.passed,
                        qa_details=validation.qa_details,
                        error_message=None if validation.passed else "Validation checks failed",
                    )
                    await session.commit()

                    variant_results.append({
                        "variant": variant,
                        "render_id": str(render.id),
                        "status": render.status,
                        "file_path": output_path,
                        "validation_passed": validation.passed,
                        "qa_details": validation.qa_details,
                    })

                except Exception as exc:  # noqa: BLE001 — worker catches all to mark failed
                    logger.exception("Render failed for variant %s", variant)
                    await repo.update_render(
                        render.id,
                        status="failed",
                        error_message=str(exc)[:1000],
                    )
                    await session.commit()
                    variant_results.append({
                        "variant": variant,
                        "render_id": str(render.id),
                        "status": "failed",
                        "error": str(exc)[:1000],
                    })

            await session.close()
            await engine.dispose()

            all_passed = all(
                r.get("validation_passed", False) for r in variant_results
                if r.get("status") not in ("skipped", "failed")
            )

            return {
                "draft_id": draft_id,
                "version": version,
                "variants": variant_results,
                "all_validated": all_passed,
            }

    return asyncio.run(_run())
