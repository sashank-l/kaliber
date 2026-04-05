"""
Celery application configuration.
"""
from celery import Celery
from app.config import settings

celery_app = Celery(
    "kaliber",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.workers.resume_parser",
        "app.workers.screening",
        "app.workers.evaluation",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "workers.resume_parser.*": {"queue": "parsing"},
        "workers.screening.*": {"queue": "screening"},
        "workers.evaluation.*": {"queue": "evaluation"},
    },
)
