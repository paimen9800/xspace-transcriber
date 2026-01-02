from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from datetime import datetime
from enum import Enum


class JobStatus(str, Enum):
    QUEUED = "queued"
    DOWNLOADING = "downloading"
    TRANSCRIBING = "transcribing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobCreate(BaseModel):
    space_url: str


class TranscriptSegment(BaseModel):
    timestamp: str
    text: str


class JobMetadata(BaseModel):
    duration: Optional[int] = None  # seconds
    file_size: Optional[int] = None  # bytes
    language: Optional[str] = None


class JobResult(BaseModel):
    audio_url: Optional[str] = None
    transcript: Optional[List[TranscriptSegment]] = None
    metadata: Optional[JobMetadata] = None


class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    progress: int  # 0-100
    current_step: Optional[str] = None
    estimated_time_remaining: Optional[int] = None  # seconds
    created_at: datetime
    updated_at: datetime
    error_message: Optional[str] = None
    result: Optional[JobResult] = None


class JobCreateResponse(BaseModel):
    job_id: str
    status: JobStatus
    created_at: datetime
