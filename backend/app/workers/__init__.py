"""Placeholder worker package."""

from app.workers.render_job import render_draft_task
from app.workers.story_generation_job import (
    story_generation_task,
    generate_story_outline_task,
    generate_story_beats_task,
    generate_story_characters_task,
    generate_full_story_task,
    refine_beat_task,
)

# Backward compatibility aliases
generate_story_job = story_generation_task
generate_beats_job = generate_story_beats_task
generate_characters_job = generate_story_characters_task
export_story_job = generate_full_story_task
health_check_job = refine_beat_task
render_job = render_draft_task

__all__ = [
    "story_generation_task",
    "generate_story_outline_task",
    "generate_story_beats_task",
    "generate_story_characters_task",
    "generate_full_story_task",
    "refine_beat_task",
    "render_draft_task",
    # Backward compatibility
    "generate_story_job",
    "generate_beats_job",
    "generate_characters_job",
    "export_story_job",
    "health_check_job",
    "render_job",
]
