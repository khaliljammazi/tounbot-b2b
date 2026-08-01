"""Minimal Celery application for the isolated local-TTS worker."""

import os

from celery import Celery

celery_app = Celery(
    "tounbot_tts",
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1"),
    include=["backend.tasks.tts"],
)
celery_app.conf.update(
    task_track_started=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    result_expires=3600,
    task_routes={"backend.tasks.tts.*": {"queue": "tts"}},
)
