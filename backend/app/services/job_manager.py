import json
import redis
from typing import Optional
from datetime import datetime, timedelta
from uuid import uuid4
from app.core.config import settings
from app.schemas.job import JobStatus, JobResponse, JobResult


class JobManager:
    """Manage job state in Redis"""

    def __init__(self):
        self.redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
        self.job_prefix = "job:"
        self.job_ttl = settings.FILE_RETENTION_HOURS * 3600  # Convert to seconds

    def create_job(self, space_url: str) -> str:
        """Create a new job and return job_id"""
        job_id = str(uuid4())
        job_data = {
            "job_id": job_id,
            "space_url": space_url,
            "status": JobStatus.QUEUED,
            "progress": 0,
            "current_step": "queued",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "error_message": None,
            "result": None
        }

        # Store in Redis with TTL
        self.redis_client.setex(
            f"{self.job_prefix}{job_id}",
            self.job_ttl,
            json.dumps(job_data)
        )

        return job_id

    def get_job(self, job_id: str) -> Optional[dict]:
        """Get job data by job_id"""
        data = self.redis_client.get(f"{self.job_prefix}{job_id}")
        if data:
            return json.loads(data)
        return None

    def update_job(self, job_id: str, **kwargs) -> bool:
        """Update job fields"""
        job_data = self.get_job(job_id)
        if not job_data:
            return False

        # Update fields
        for key, value in kwargs.items():
            if value is not None:
                job_data[key] = value

        job_data["updated_at"] = datetime.utcnow().isoformat()

        # Save back to Redis
        self.redis_client.setex(
            f"{self.job_prefix}{job_id}",
            self.job_ttl,
            json.dumps(job_data)
        )

        return True

    def update_progress(self, job_id: str, status: JobStatus, progress: int, current_step: str):
        """Update job progress"""
        return self.update_job(
            job_id,
            status=status,
            progress=progress,
            current_step=current_step
        )

    def set_completed(self, job_id: str, result: dict):
        """Mark job as completed with result"""
        return self.update_job(
            job_id,
            status=JobStatus.COMPLETED,
            progress=100,
            current_step="completed",
            result=result
        )

    def set_failed(self, job_id: str, error_message: str):
        """Mark job as failed"""
        return self.update_job(
            job_id,
            status=JobStatus.FAILED,
            error_message=error_message
        )

    def delete_job(self, job_id: str) -> bool:
        """Delete a job"""
        return bool(self.redis_client.delete(f"{self.job_prefix}{job_id}"))
