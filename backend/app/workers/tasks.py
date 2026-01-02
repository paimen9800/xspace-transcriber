import os
import asyncio
from celery import Task
from app.core.celery_app import celery_app
from app.services.downloader import SpaceDownloader
from app.services.transcriber import AudioTranscriber
from app.services.job_manager import JobManager
from app.schemas.job import JobStatus
from app.core.config import settings


class CallbackTask(Task):
    """Base task with callbacks"""

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Handle task failure"""
        job_id = args[0] if args else None
        if job_id:
            job_manager = JobManager()
            job_manager.set_failed(job_id, str(exc))


@celery_app.task(bind=True, base=CallbackTask, name="process_space")
def process_space(self, job_id: str, space_url: str):
    """
    Main task to process X Space: download + transcribe

    Args:
        job_id: Job ID for tracking
        space_url: URL of the X Space
    """
    job_manager = JobManager()

    try:
        # 10%: ダウンロード開始
        job_manager.update_progress(
            job_id,
            status=JobStatus.DOWNLOADING,
            progress=10,
            current_step="downloading"
        )

        # Step 1: Download audio
        output_dir = os.path.join(settings.FILE_STORAGE_PATH, job_id)
        os.makedirs(output_dir, exist_ok=True)

        # Run async download in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        audio_path, download_metadata = loop.run_until_complete(
            SpaceDownloader.download(space_url, output_dir)
        )
        loop.close()

        # 40%: ダウンロード完了
        job_manager.update_progress(
            job_id,
            status=JobStatus.DOWNLOADING,
            progress=40,
            current_step="download_complete"
        )

        # 50%: 文字起こし開始
        job_manager.update_progress(
            job_id,
            status=JobStatus.TRANSCRIBING,
            progress=50,
            current_step="transcribing"
        )

        # Step 2: Transcribe audio
        transcriber = AudioTranscriber()

        # 65%: Geminiファイルアップロード
        job_manager.update_progress(
            job_id,
            status=JobStatus.TRANSCRIBING,
            progress=65,
            current_step="uploading_to_gemini"
        )

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        segments, transcribe_metadata = loop.run_until_complete(
            transcriber.transcribe(audio_path)
        )
        loop.close()

        # 80%: 文字起こし完了、パース中
        job_manager.update_progress(
            job_id,
            status=JobStatus.TRANSCRIBING,
            progress=80,
            current_step="parsing_transcript"
        )

        # Save transcript to file
        transcript_path = os.path.join(output_dir, "transcript")
        AudioTranscriber.save_transcript(segments, transcript_path, format="txt")

        # 95%: ファイル保存中
        job_manager.update_progress(
            job_id,
            status=JobStatus.TRANSCRIBING,
            progress=95,
            current_step="saving_files"
        )

        # Update status: Completed
        result = {
            "audio_url": f"/files/{job_id}/{os.path.basename(audio_path)}",
            "transcript_url": f"/files/{job_id}/transcript.txt",
            "transcript": [seg.dict() for seg in segments],
            "metadata": {
                "duration": transcribe_metadata.get("duration", 0),
                "file_size": download_metadata.get("file_size", 0),
                "language": transcribe_metadata.get("language", "unknown")
            }
        }

        job_manager.set_completed(job_id, result)

        return {"status": "success", "job_id": job_id}

    except Exception as e:
        # Task failure is handled by on_failure callback
        raise


@celery_app.task(bind=True, base=CallbackTask, name="process_uploaded_audio")
def process_uploaded_audio(self, job_id: str, audio_path: str, metadata: dict, space_url: str = None):
    """
    Process uploaded audio file: transcribe only (no download)

    Args:
        job_id: Job ID for tracking
        audio_path: Path to uploaded audio file
        metadata: File metadata (size, format, etc.)
        space_url: Optional Space URL for reference
    """
    job_manager = JobManager()

    try:
        # 10%: 文字起こし開始
        job_manager.update_progress(
            job_id,
            status=JobStatus.TRANSCRIBING,
            progress=10,
            current_step="transcribing"
        )

        # Transcribe audio
        transcriber = AudioTranscriber()

        # 30%: Geminiファイルアップロード開始
        job_manager.update_progress(
            job_id,
            status=JobStatus.TRANSCRIBING,
            progress=30,
            current_step="uploading_to_gemini"
        )

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        # 50%: 文字起こし処理中
        job_manager.update_progress(
            job_id,
            status=JobStatus.TRANSCRIBING,
            progress=50,
            current_step="processing_transcription"
        )

        segments, transcribe_metadata = loop.run_until_complete(
            transcriber.transcribe(audio_path)
        )
        loop.close()

        # 70%: 文字起こし完了、パース中
        job_manager.update_progress(
            job_id,
            status=JobStatus.TRANSCRIBING,
            progress=70,
            current_step="parsing_transcript"
        )

        # Save transcript to file
        output_dir = os.path.dirname(audio_path)
        transcript_path = os.path.join(output_dir, "transcript")
        AudioTranscriber.save_transcript(segments, transcript_path, format="txt")

        # 90%: ファイル保存中
        job_manager.update_progress(
            job_id,
            status=JobStatus.TRANSCRIBING,
            progress=90,
            current_step="saving_files"
        )

        # Build result
        result = {
            "audio_url": f"/files/{job_id}/{os.path.basename(audio_path)}",
            "transcript_url": f"/files/{job_id}/transcript.txt",
            "transcript": [seg.dict() for seg in segments],
            "metadata": {
                "duration": transcribe_metadata.get("duration", 0),
                "file_size": metadata.get("file_size", 0),
                "format": metadata.get("format", "unknown"),
                "language": transcribe_metadata.get("language", "unknown"),
                "original_filename": metadata.get("original_filename", ""),
                "upload_source": metadata.get("upload_source", "direct_upload")
            }
        }

        if space_url:
            result["metadata"]["space_url"] = space_url

        job_manager.set_completed(job_id, result)

        return {"status": "success", "job_id": job_id}

    except Exception as e:
        # Task failure is handled by on_failure callback
        raise
