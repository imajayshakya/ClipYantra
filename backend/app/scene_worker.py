"""Celery entry point for durable scene dispatch envelopes."""

from celery import Celery

from app.core.config import get_settings

app = Celery(
    "scene-worker",
    broker=get_settings().CELERY_BROKER_URL,
    include=["app.services.scene_detection_job", "app.services.candidate_analysis_job"],
)
app.conf.task_default_queue = "clipyantra.processing.v1"
