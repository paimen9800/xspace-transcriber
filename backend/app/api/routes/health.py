from fastapi import APIRouter, HTTPException
from app.services.job_manager import JobManager
import redis

router = APIRouter()


@router.get("/health")
async def health_check():
    """
    Health check endpoint

    - Checks if Redis is accessible
    - Returns service status
    """
    try:
        job_manager = JobManager()
        # Test Redis connection
        job_manager.redis_client.ping()

        return {
            "status": "healthy",
            "service": "X Space Transcriber API",
            "redis": "connected"
        }
    except redis.ConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Redis connection failed"
        )
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Health check failed: {str(e)}"
        )
