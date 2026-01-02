from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional
import os
import uuid
import shutil
from pathlib import Path
from app.core.config import settings
from app.workers.tasks import process_uploaded_audio

router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("/audio")
async def upload_audio_file(
    file: UploadFile = File(...),
    space_url: Optional[str] = None
):
    """
    Upload audio file directly for transcription

    This bypasses the Twitter Space download step and processes
    uploaded audio files directly.
    """

    # Validate file type
    allowed_extensions = ['.m4a', '.mp3', '.wav', '.aac', '.flac', '.ogg']
    file_ext = os.path.splitext(file.filename)[1].lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_ext}. Allowed: {', '.join(allowed_extensions)}"
        )

    # Generate job ID
    job_id = str(uuid.uuid4())

    # Create job directory
    job_dir = os.path.join(settings.FILE_STORAGE_PATH, job_id)
    Path(job_dir).mkdir(parents=True, exist_ok=True)

    # Save uploaded file
    audio_filename = f"uploaded{file_ext}"
    audio_path = os.path.join(job_dir, audio_filename)

    try:
        with open(audio_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Get file size
        file_size = os.path.getsize(audio_path)

        # Check file size limit
        max_size_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
        if file_size > max_size_bytes:
            os.remove(audio_path)
            os.rmdir(job_dir)
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size: {settings.MAX_FILE_SIZE_MB}MB"
            )

        # Create metadata
        metadata = {
            "original_filename": file.filename,
            "file_size": file_size,
            "format": file_ext[1:],  # Remove dot
            "upload_source": "direct_upload"
        }

        # Queue transcription task
        task = process_uploaded_audio.delay(
            job_id=job_id,
            audio_path=audio_path,
            metadata=metadata,
            space_url=space_url
        )

        return JSONResponse(
            status_code=201,
            content={
                "job_id": job_id,
                "status": "queued",
                "message": "Audio file uploaded successfully. Transcription will begin shortly.",
                "file_info": {
                    "filename": file.filename,
                    "size_bytes": file_size,
                    "format": file_ext[1:]
                }
            }
        )

    except Exception as e:
        # Cleanup on error
        if os.path.exists(audio_path):
            os.remove(audio_path)
        if os.path.exists(job_dir):
            try:
                os.rmdir(job_dir)
            except:
                pass

        raise HTTPException(
            status_code=500,
            detail=f"Failed to upload file: {str(e)}"
        )
