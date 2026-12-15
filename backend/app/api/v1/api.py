"""ClipYantra API v1 Router Aggregator."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    health,
    processing,
    scenes,
    transcription,
    providers,
    user_preferences,
    stories,
    story_beats,
    story_characters,
    story_templates,
)

api_router = APIRouter()
api_router.include_router(auth.router)

# Health check endpoints
api_router.include_router(health.router, prefix="/health", tags=["health"])

# Transcription endpoints (ING-003)
api_router.include_router(transcription.router, tags=["transcription"])

# Scene detection endpoints (ING-004)
api_router.include_router(scenes.router, tags=["scenes"])

# Processing endpoints (PROC-001)
api_router.include_router(processing.router, tags=["processing"])
api_router.include_router(processing.jobs_router, tags=["processing"])

# Provider evaluation endpoints (PROC-001-LIVE-01)
api_router.include_router(providers.router, tags=["providers"])

# User preferences endpoints (PROC-001-LIVE-03)
api_router.include_router(user_preferences.router, tags=["user"])

# Story Studio endpoints (AI-STORY-STUDIO-FOUNDATION-v1)
api_router.include_router(stories.router, prefix="/stories", tags=["stories"])
api_router.include_router(story_beats.router, prefix="/stories", tags=["story-beats"])
api_router.include_router(story_characters.workspace_router, tags=["workspace-characters"])
api_router.include_router(story_characters.story_router, tags=["story-characters"])
api_router.include_router(story_characters.character_router, tags=["characters"])
api_router.include_router(story_templates.router, prefix="/templates", tags=["story-templates"])

# Source management endpoints
# Note: source_store will be injected via create_app, so we don't include it here
# The actual sources router is created in create_app with the source_store

# Placeholder for future feature routers
# from app.api.v1.endpoints import ingestion, media, publishing
# api_router.include_router(ingestion.router, prefix="/ingestion", tags=["ingestion"])
# api_router.include_router(media.router, prefix="/media", tags=["media"])
# api_router.include_router(publishing.router, prefix="/publishing", tags=["publishing"])
