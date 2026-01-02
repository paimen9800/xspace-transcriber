from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from app.schemas.job import JobCreate, JobCreateResponse, JobResponse, JobStatus
from app.services.job_manager import JobManager
from app.services.downloader import AudioDownloader
from app.services.transcriber import AudioTranscriber
from app.workers.tasks import process_space
from datetime import datetime
import google.generativeai as genai
from app.core.config import settings

router = APIRouter()
job_manager = JobManager()


class SummarizeRequest(BaseModel):
    transcript: str


class SummarizeResponse(BaseModel):
    summary: str


class ExtractTasksRequest(BaseModel):
    transcript: str


class ExtractTasksResponse(BaseModel):
    tasks: str


@router.post("/jobs", response_model=JobCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_job(job_create: JobCreate):
    """
    Create a new transcription job

    - Validates the media URL
    - Creates a job in the queue
    - Starts async processing
    """
    # Check if it's a live broadcast (not supported)
    if AudioDownloader.is_live_broadcast(job_create.space_url):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ライブ配信中のスペースは文字起こしできません。配信終了後にアーカイブされたURLでお試しください。"
        )

    # Validate URL (now accepts any http/https URL)
    if not AudioDownloader.validate_url(job_create.space_url):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="有効なURLを入力してください（http:// または https:// で始まる必要があります）"
        )

    # Create job
    job_id = job_manager.create_job(job_create.space_url)

    # Queue the processing task
    process_space.delay(job_id, job_create.space_url)

    return JobCreateResponse(
        job_id=job_id,
        status=JobStatus.QUEUED,
        created_at=datetime.utcnow()
    )


@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job(job_id: str):
    """
    Get job status and details

    - Returns current processing status
    - Shows progress percentage
    - Includes result when completed
    """
    job_data = job_manager.get_job(job_id)

    if not job_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )

    # Parse datetime strings
    created_at = datetime.fromisoformat(job_data["created_at"])
    updated_at = datetime.fromisoformat(job_data["updated_at"])

    # Calculate estimated time remaining (simple heuristic)
    estimated_time_remaining = None
    if job_data["status"] in [JobStatus.DOWNLOADING, JobStatus.TRANSCRIBING]:
        # Rough estimate: 5 minutes total processing time
        elapsed = (datetime.utcnow() - created_at).total_seconds()
        progress = job_data["progress"]
        if progress > 0:
            total_estimated = (elapsed / progress) * 100
            estimated_time_remaining = max(0, int(total_estimated - elapsed))

    return JobResponse(
        job_id=job_data["job_id"],
        status=job_data["status"],
        progress=job_data["progress"],
        current_step=job_data.get("current_step"),
        estimated_time_remaining=estimated_time_remaining,
        created_at=created_at,
        updated_at=updated_at,
        error_message=job_data.get("error_message"),
        result=job_data.get("result")
    )


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(job_id: str):
    """
    Delete a job

    - Removes job from Redis
    - Note: Does not delete files (handled by cleanup script)
    """
    success = job_manager.delete_job(job_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )

    return None


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize_transcript(request: SummarizeRequest):
    """
    Summarize a transcript using Gemini API

    - Takes transcript text
    - Returns a concise summary
    """
    if not request.transcript or len(request.transcript.strip()) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transcript text is required"
        )

    try:
        # Configure Gemini
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-2.5-flash')

        # Create summary prompt
        prompt = f"""
以下の文字起こしテキストを要約してください。

要約のポイント：
- 主要なトピックと議論の流れを簡潔にまとめる
- 重要な発言や結論を含める
- 3-5段落程度で読みやすくまとめる
- 箇条書きを使って整理する

文字起こしテキスト：
{request.transcript}

要約：
"""

        # Generate summary
        response = model.generate_content(prompt)
        summary = response.text

        return SummarizeResponse(summary=summary)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate summary: {str(e)}"
        )


@router.post("/extract-tasks", response_model=ExtractTasksResponse)
async def extract_tasks(request: ExtractTasksRequest):
    """
    Extract action items and tasks from transcript using Gemini API

    - Takes transcript text
    - Returns a list of actionable tasks
    """
    if not request.transcript or len(request.transcript.strip()) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transcript text is required"
        )

    try:
        # Configure Gemini
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-2.5-flash')

        # Create task extraction prompt
        prompt = f"""
以下の文字起こしテキストから、具体的なアクションアイテム・タスク・TODOを抽出してください。

## 優先度判断の基準：

**【優先度：高】に分類するタスク：**
- 期限が1週間以内に設定されているもの
- 他のタスクの前提条件となる、依存関係の起点となるもの
- 戦略的な意思決定や重要な判断が必要なもの
- 複数の人・チーム・部門に影響を与えるもの
- 緊急かつ重要（すぐに対応が必要で、影響が大きい）

**【優先度：中】に分類するタスク：**
- 期限が1週間〜1ヶ月程度のもの
- 単独で実行可能な重要タスク
- 特定の担当者のみに関わるもの
- 重要だが緊急性は低いもの

**【優先度：低】に分類するタスク：**
- 期限が明示されていない、または1ヶ月以上先のもの
- 継続的な改善タスクや、長期的な取り組み
- 影響範囲が限定的なもの
- 緊急でも重要でもないもの

## 抽出のポイント：
- 会議や議論の中で決定された行動項目を明確にする
- 誰が何をいつまでにやるべきかを整理する
- 具体的で実行可能なタスクに分解する
- 曖昧な表現を避け、アクション指向の文言にする

## 出力形式：

### 【優先度：高】
- [ ] タスク内容（担当者：XX、期限：YYYY-MM-DD）
- [ ] タスク内容（担当者：XX、期限：未定）

### 【優先度：中】
- [ ] タスク内容（担当者：XX）

### 【優先度：低】
- [ ] タスク内容

※ 担当者や期限が明示されていない場合は省略可
※ タスクがない場合は「アクションアイテムは特定されませんでした」と記載

文字起こしテキスト：
{request.transcript}

アクションアイテム：
"""

        # Generate tasks
        response = model.generate_content(prompt)
        tasks = response.text

        return ExtractTasksResponse(tasks=tasks)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to extract tasks: {str(e)}"
        )
