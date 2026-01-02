from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "xspace_transcriber",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.workers.tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Tokyo",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=18000,  # 5 hours max (for long live spaces)
    task_soft_time_limit=17700,  # 4 hours 55 minutes soft limit
)
