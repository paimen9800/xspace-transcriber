"""URL preview API - fetch media info from various platforms"""
import subprocess
import json
import re
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Optional
from app.core.config import settings
import os

router = APIRouter()


class PreviewRequest(BaseModel):
    url: str


class PreviewResponse(BaseModel):
    url: str
    platform: str
    platform_icon: str
    title: str
    uploader: Optional[str] = None
    duration: Optional[int] = None  # seconds
    duration_string: Optional[str] = None
    thumbnail: Optional[str] = None
    is_live: bool = False
    supported: bool = True
    error_message: Optional[str] = None


# Direct audio file extensions
AUDIO_EXTENSIONS = ['.m4a', '.mp3', '.wav', '.aac', '.flac', '.ogg', '.opus', '.webm']

# Platform detection patterns
PLATFORM_PATTERNS = {
    "direct_audio": {
        "patterns": [
            r'https?://.*\.(m4a|mp3|wav|aac|flac|ogg|opus|webm)(\?.*)?$',
        ],
        "name": "音声ファイル",
        "icon": "🎵",
        "direct": True,  # Direct download, no yt-dlp needed
    },
    "hls_segment": {
        "patterns": [
            r'https?://.*\.(ts)(\?.*)?$',
            r'https?://.*\.(m3u8)(\?.*)?$',
        ],
        "name": "HLSストリーム",
        "icon": "📡",
        "direct": True,  # Will be handled by custom HLS downloader
        "hls": True,
    },
    "twitter_space": {
        "patterns": [
            r'https?://(?:twitter\.com|x\.com)/i/spaces/([a-zA-Z0-9]+)',
            r'https?://(?:twitter\.com|x\.com)/.*spaces/([a-zA-Z0-9]+)',
        ],
        "name": "X (Twitter) Space",
        "icon": "𝕏",
    },
    "twitter_broadcast": {
        "patterns": [
            r'https?://(?:twitter\.com|x\.com)/i/broadcasts/([a-zA-Z0-9]+)',
        ],
        "name": "X (Twitter) Broadcast",
        "icon": "𝕏",
    },
    "youtube": {
        "patterns": [
            r'https?://(?:www\.)?youtube\.com/watch\?v=([a-zA-Z0-9_-]+)',
            r'https?://youtu\.be/([a-zA-Z0-9_-]+)',
            r'https?://(?:www\.)?youtube\.com/live/([a-zA-Z0-9_-]+)',
        ],
        "name": "YouTube",
        "icon": "▶️",
    },
    "radiko": {
        "patterns": [
            r'https?://radiko\.jp/',
        ],
        "name": "Radiko",
        "icon": "📻",
    },
    "standfm": {
        "patterns": [
            r'https?://stand\.fm/episodes/([a-zA-Z0-9]+)',
            r'https?://stand\.fm/channels/([a-zA-Z0-9]+)',
        ],
        "name": "stand.fm",
        "icon": "🎙️",
        "unsupported": True,  # Requires JavaScript rendering
    },
    "voicy": {
        "patterns": [
            r'https?://voicy\.jp/channel/(\d+)/(\d+)',
            r'https?://voicy\.jp/channel/(\d+)',
        ],
        "name": "Voicy",
        "icon": "🎧",
        # yt-dlp対応済み
    },
    "utage": {
        "patterns": [
            r'https?://utage-system\.com/p/([a-zA-Z0-9]+)',
            r'https?://.*\.utage-system\.com/',
        ],
        "name": "UTAGE",
        "icon": "🎓",
        "spa": True,  # Requires browser-based extraction
    },
    "spotify": {
        "patterns": [
            r'https?://open\.spotify\.com/',
        ],
        "name": "Spotify",
        "icon": "🎵",
    },
    "apple_podcasts": {
        "patterns": [
            r'https?://podcasts\.apple\.com/',
        ],
        "name": "Apple Podcasts",
        "icon": "🍎",
    },
    "anchor": {
        "patterns": [
            r'https?://anchor\.fm/',
        ],
        "name": "Anchor.fm",
        "icon": "⚓",
    },
    "soundcloud": {
        "patterns": [
            r'https?://soundcloud\.com/',
        ],
        "name": "SoundCloud",
        "icon": "☁️",
    },
    "tiktok": {
        "patterns": [
            r'https?://(?:www\.)?tiktok\.com/',
        ],
        "name": "TikTok",
        "icon": "🎵",
    },
    "instagram": {
        "patterns": [
            r'https?://(?:www\.)?instagram\.com/',
        ],
        "name": "Instagram",
        "icon": "📸",
    },
    "twitch": {
        "patterns": [
            r'https?://(?:www\.)?twitch\.tv/',
        ],
        "name": "Twitch",
        "icon": "📺",
    },
    "niconico": {
        "patterns": [
            r'https?://(?:www\.)?nicovideo\.jp/',
            r'https?://nico\.ms/',
        ],
        "name": "ニコニコ動画",
        "icon": "📺",
    },
}


def detect_platform(url: str) -> tuple[str, str, str, bool, bool, bool]:
    """Detect platform from URL

    Returns:
        tuple of (platform_key, platform_name, platform_icon, is_unsupported, is_direct, is_spa)
    """
    for key, info in PLATFORM_PATTERNS.items():
        for pattern in info["patterns"]:
            if re.match(pattern, url, re.IGNORECASE):
                return key, info["name"], info["icon"], info.get("unsupported", False), info.get("direct", False), info.get("spa", False)

    return "unknown", "Unknown", "🔗", False, False, False


def format_duration(seconds: int) -> str:
    """Format seconds to human readable duration"""
    if seconds is None:
        return None

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes}:{secs:02d}"


@router.post("/preview", response_model=PreviewResponse)
async def preview_url(request: PreviewRequest):
    """
    Get preview information for a media URL

    Uses yt-dlp --dump-json to fetch metadata
    """
    url = request.url.strip()

    if not url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="URL is required"
        )

    # Detect platform
    platform_key, platform_name, platform_icon, is_unsupported, is_direct, is_spa = detect_platform(url)

    # Handle SPA sites (UTAGE, etc.)
    if is_spa:
        return PreviewResponse(
            url=url,
            platform=platform_name,
            platform_icon=platform_icon,
            title=f"{platform_name}コンテンツ (自動検出)",
            supported=True,
        )

    # Check if platform is unsupported
    if is_unsupported:
        return PreviewResponse(
            url=url,
            platform=platform_name,
            platform_icon=platform_icon,
            title="",
            supported=False,
            error_message=f"{platform_name}は自動ダウンロードに対応していません。音声ファイルをダウンロードしてからアップロードしてください。"
        )

    # Handle direct audio file URLs and HLS streams
    if is_direct:
        # Extract filename from URL
        from urllib.parse import urlparse, unquote
        parsed = urlparse(url)
        filename = unquote(parsed.path.split('/')[-1])

        # Check if this is an HLS segment (numbered .ts file)
        hls_info = ""
        if platform_key == "hls_segment":
            import re
            ts_match = re.search(r'(\d+)\.ts(\?.*)?$', filename)
            if ts_match:
                hls_info = " (HLSセグメント - 自動的に全セグメントをダウンロードします)"

        return PreviewResponse(
            url=url,
            platform=platform_name,
            platform_icon=platform_icon,
            title=filename + hls_info,
            supported=True,
        )

    # Build yt-dlp command for metadata extraction
    cmd = [
        "yt-dlp",
        "--dump-json",
        "--no-download",
        "--no-warnings",
        url
    ]

    # Add cookies for Twitter/X
    if platform_key in ["twitter_space", "twitter_broadcast"]:
        if os.path.exists(settings.TWITTER_COOKIE_FILE):
            cmd.extend(["--cookies", settings.TWITTER_COOKIE_FILE])

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30  # 30 seconds timeout
        )

        if result.returncode != 0:
            error_msg = result.stderr or result.stdout or "Unknown error"

            # Check for common error patterns
            if "Unsupported URL" in error_msg:
                return PreviewResponse(
                    url=url,
                    platform=platform_name,
                    platform_icon=platform_icon,
                    title="",
                    supported=False,
                    error_message="このURLはyt-dlpでサポートされていません。音声ファイルを直接アップロードしてください。"
                )
            elif "Sign in" in error_msg or "login" in error_msg.lower():
                return PreviewResponse(
                    url=url,
                    platform=platform_name,
                    platform_icon=platform_icon,
                    title="",
                    supported=False,
                    error_message="認証が必要です。Cookieの設定を確認してください。"
                )
            elif "Private" in error_msg or "private" in error_msg.lower():
                return PreviewResponse(
                    url=url,
                    platform=platform_name,
                    platform_icon=platform_icon,
                    title="",
                    supported=False,
                    error_message="このコンテンツはプライベートです。"
                )
            elif "not available" in error_msg.lower():
                return PreviewResponse(
                    url=url,
                    platform=platform_name,
                    platform_icon=platform_icon,
                    title="",
                    supported=False,
                    error_message="このコンテンツは利用できません（削除された可能性があります）。"
                )

            return PreviewResponse(
                url=url,
                platform=platform_name,
                platform_icon=platform_icon,
                title="",
                supported=False,
                error_message=f"情報の取得に失敗しました: {error_msg[:200]}"
            )

        # Parse JSON output
        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError:
            return PreviewResponse(
                url=url,
                platform=platform_name,
                platform_icon=platform_icon,
                title="",
                supported=False,
                error_message="メタデータの解析に失敗しました"
            )

        # Extract metadata
        duration = data.get("duration")
        duration_string = format_duration(int(duration)) if duration else None

        return PreviewResponse(
            url=url,
            platform=data.get("extractor", platform_name) or platform_name,
            platform_icon=platform_icon,
            title=data.get("title", ""),
            uploader=data.get("uploader") or data.get("channel") or data.get("creator"),
            duration=int(duration) if duration else None,
            duration_string=duration_string,
            thumbnail=data.get("thumbnail"),
            is_live=data.get("is_live", False),
            supported=True,
        )

    except subprocess.TimeoutExpired:
        return PreviewResponse(
            url=url,
            platform=platform_name,
            platform_icon=platform_icon,
            title="",
            supported=False,
            error_message="情報取得がタイムアウトしました（30秒）"
        )
    except Exception as e:
        return PreviewResponse(
            url=url,
            platform=platform_name,
            platform_icon=platform_icon,
            title="",
            supported=False,
            error_message=f"エラーが発生しました: {str(e)}"
        )


@router.get("/platforms")
async def list_platforms():
    """List all known platforms with their patterns"""
    platforms = []
    for key, info in PLATFORM_PATTERNS.items():
        platforms.append({
            "key": key,
            "name": info["name"],
            "icon": info["icon"],
        })
    return {"platforms": platforms}
