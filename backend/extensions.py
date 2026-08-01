"""Application extensions and queue configuration."""

import os

from celery import Celery
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_session import Session

from backend.utils.config import CELERY_BROKER_URL, CELERY_RESULT_BACKEND, REDIS_URL

session_store = Session()
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["120 per minute"],
    storage_uri=os.getenv("RATELIMIT_STORAGE_URI", REDIS_URL),
)
celery_app = Celery(
    "tounbot",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
    include=[
        "backend.tasks.voice", "backend.tasks.ingestion",
        "backend.tasks.evaluation", "backend.tasks.scraping"
    ],
)
celery_app.conf.update(
    task_track_started=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    result_expires=3600,
    task_routes={
        "backend.tasks.voice.*": {"queue": "voice"},
        "backend.tasks.tts.*": {"queue": "tts"},
        "backend.tasks.ingestion.*": {"queue": "maintenance"},
        "backend.tasks.evaluation.*": {"queue": "maintenance"},
        "backend.tasks.scraping.*": {"queue": "maintenance"},
    },
)
