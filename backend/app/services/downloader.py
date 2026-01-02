import subprocess
import os
import re
import hashlib
from typing import Optional, Tuple
from pathlib import Path
from app.core.config import settings


class AudioDownloader:
    """Universal audio downloader using yt-dlp"""

    # Direct audio file extensions
    AUDIO_EXTENSIONS = ['.m4a', '.mp3', '.wav', '.aac', '.flac', '.ogg', '.opus', '.webm']

    # Platform detection patterns (same as preview.py)
    PLATFORM_PATTERNS = {
        "direct_audio": {
            "patterns": [
                r'https?://.*\.(m4a|mp3|wav|aac|flac|ogg|opus|webm)(\?.*)?$',
            ],
            "name": "音声ファイル",
            "needs_cookies": False,
            "direct": True,
        },
        "hls_segment": {
            "patterns": [
                r'https?://.*\.(ts)(\?.*)?$',
                r'https?://.*\.(m3u8)(\?.*)?$',
            ],
            "name": "HLSストリーム",
            "needs_cookies": False,
            "direct": True,
            "hls": True,
        },
        "twitter_space": {
            "patterns": [
                r'https?://(?:twitter\.com|x\.com)/i/spaces/([a-zA-Z0-9]+)',
                r'https?://(?:twitter\.com|x\.com)/.*spaces/([a-zA-Z0-9]+)',
            ],
            "name": "X (Twitter) Space",
            "needs_cookies": True,
        },
        "twitter_broadcast": {
            "patterns": [
                r'https?://(?:twitter\.com|x\.com)/i/broadcasts/([a-zA-Z0-9]+)',
            ],
            "name": "X (Twitter) Broadcast",
            "needs_cookies": True,
        },
        "youtube": {
            "patterns": [
                r'https?://(?:www\.)?youtube\.com/watch\?v=([a-zA-Z0-9_-]+)',
                r'https?://youtu\.be/([a-zA-Z0-9_-]+)',
                r'https?://(?:www\.)?youtube\.com/live/([a-zA-Z0-9_-]+)',
            ],
            "name": "YouTube",
            "needs_cookies": False,
        },
        "radiko": {
            "patterns": [
                r'https?://radiko\.jp/',
            ],
            "name": "Radiko",
            "needs_cookies": False,
        },
        "standfm": {
            "patterns": [
                r'https?://stand\.fm/episodes/([a-zA-Z0-9]+)',
                r'https?://stand\.fm/channels/([a-zA-Z0-9]+)',
            ],
            "name": "stand.fm",
            "needs_cookies": False,
            "unsupported": True,  # Requires JavaScript rendering, not supported
        },
        "voicy": {
            "patterns": [
                r'https?://voicy\.jp/channel/(\d+)/(\d+)',
                r'https?://voicy\.jp/channel/(\d+)',
            ],
            "name": "Voicy",
            "needs_cookies": False,
            # yt-dlp対応済み - パブリックAPI使用
        },
        "utage": {
            "patterns": [
                r'https?://utage-system\.com/p/([a-zA-Z0-9]+)',
                r'https?://.*\.utage-system\.com/',
            ],
            "name": "UTAGE",
            "needs_cookies": False,
            "spa": True,  # Requires browser-based extraction
        },
    }

    @staticmethod
    def detect_platform(url: str) -> Tuple[str, str, bool, bool, bool, bool]:
        """Detect platform from URL

        Returns:
            tuple of (platform_key, platform_name, needs_cookies, is_unsupported, is_direct, is_spa)
        """
        for key, info in AudioDownloader.PLATFORM_PATTERNS.items():
            for pattern in info["patterns"]:
                if re.match(pattern, url, re.IGNORECASE):
                    return (
                        key,
                        info["name"],
                        info.get("needs_cookies", False),
                        info.get("unsupported", False),
                        info.get("direct", False),
                        info.get("spa", False)
                    )
        return "unknown", "Unknown", False, False, False, False

    @staticmethod
    def is_live_broadcast(url: str) -> bool:
        """Check if the URL is a live broadcast (not supported)"""
        pattern = r'https?://(?:twitter\.com|x\.com)/i/broadcasts/([a-zA-Z0-9]+)'
        return re.match(pattern, url) is not None

    @staticmethod
    def is_twitter_space(url: str) -> bool:
        """Check if URL is a Twitter/X Space"""
        patterns = [
            r'https?://(?:twitter\.com|x\.com)/i/spaces/([a-zA-Z0-9]+)',
            r'https?://(?:twitter\.com|x\.com)/.*spaces/([a-zA-Z0-9]+)',
        ]
        return any(re.match(pattern, url) for pattern in patterns)

    @staticmethod
    def validate_url(url: str) -> bool:
        """Basic URL validation - accepts any URL-like string"""
        # Allow any http/https URL
        return bool(re.match(r'https?://', url))

    @staticmethod
    def extract_id(url: str) -> str:
        """Extract ID from URL or generate one from URL hash"""
        # Try to extract ID from known patterns
        for key, info in AudioDownloader.PLATFORM_PATTERNS.items():
            for pattern in info["patterns"]:
                match = re.search(pattern, url)
                if match:
                    return match.group(1)

        # Fallback: generate hash from URL
        return hashlib.md5(url.encode()).hexdigest()[:12]

    @staticmethod
    async def download_direct(url: str, output_dir: str) -> Tuple[str, dict]:
        """
        Download audio file directly from URL (for direct audio links)

        Returns:
            Tuple of (audio_file_path, metadata)
        """
        import httpx
        from urllib.parse import urlparse, unquote

        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # Extract filename from URL
        parsed = urlparse(url)
        filename = unquote(parsed.path.split('/')[-1])

        # Remove query string from filename if present
        if '?' in filename:
            filename = filename.split('?')[0]

        # Generate unique ID
        media_id = hashlib.md5(url.encode()).hexdigest()[:12]

        # Determine extension
        ext = os.path.splitext(filename)[1].lower()
        if not ext:
            ext = '.m4a'

        output_file = os.path.join(output_dir, f"{media_id}{ext}")

        try:
            print(f"Downloading direct audio from: {url}")

            async with httpx.AsyncClient(timeout=300.0, follow_redirects=True) as client:
                response = await client.get(url, headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                })
                response.raise_for_status()

                with open(output_file, 'wb') as f:
                    f.write(response.content)

            file_size = os.path.getsize(output_file)

            metadata = {
                "id": media_id,
                "platform": "direct",
                "file_size": file_size,
                "format": ext[1:]  # Remove dot
            }

            print(f"Successfully downloaded: {output_file} ({file_size} bytes)")
            return output_file, metadata

        except httpx.HTTPError as e:
            raise RuntimeError(f"HTTP error downloading audio: {str(e)}")
        except Exception as e:
            raise RuntimeError(f"Error downloading audio: {str(e)}")

    @staticmethod
    async def download_hls_segments(url: str, output_dir: str) -> Tuple[str, dict]:
        """
        Download HLS segments (.ts files) and concatenate them

        Supports patterns like video0001.ts, video0002.ts, etc.
        """
        import httpx

        Path(output_dir).mkdir(parents=True, exist_ok=True)

        media_id = hashlib.md5(url.encode()).hexdigest()[:12]

        # Check if this is a .ts file with a numbered pattern
        ts_pattern = re.search(r'(.+?)(\d+)(\.ts)(\?.*)?$', url)

        if ts_pattern:
            base_url = ts_pattern.group(1)
            num_str = ts_pattern.group(2)
            ext = ts_pattern.group(3)
            query = ts_pattern.group(4) or ""
            num_digits = len(num_str)

            print(f"Detected HLS segment pattern: {base_url}XXXX{ext}")

            # Download all segments
            segments = []
            segment_num = 1
            max_segments = 1000  # Safety limit

            async with httpx.AsyncClient(timeout=300.0, follow_redirects=True) as client:
                while segment_num <= max_segments:
                    segment_url = f"{base_url}{str(segment_num).zfill(num_digits)}{ext}{query}"

                    try:
                        response = await client.get(segment_url, headers={
                            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                        })

                        # S3/Wasabi may return 403 or 404 for non-existent files
                        if response.status_code in (403, 404):
                            print(f"Segment {segment_num} not found (HTTP {response.status_code}), stopping")
                            break

                        response.raise_for_status()

                        segment_file = os.path.join(output_dir, f"{media_id}_seg{segment_num:04d}.ts")
                        with open(segment_file, 'wb') as f:
                            f.write(response.content)

                        segments.append(segment_file)
                        print(f"Downloaded segment {segment_num}: {len(response.content)} bytes")
                        segment_num += 1

                    except httpx.HTTPStatusError as e:
                        # S3/Wasabi may return 403 or 404 for non-existent files
                        if e.response.status_code in (403, 404):
                            print(f"Segment {segment_num} not found (HTTP {e.response.status_code}), stopping")
                            break
                        raise

            if not segments:
                raise RuntimeError("No segments were downloaded")

            print(f"Downloaded {len(segments)} segments, concatenating...")

            # Concatenate segments using ffmpeg
            output_file = os.path.join(output_dir, f"{media_id}.m4a")
            concat_file = os.path.join(output_dir, f"{media_id}_concat.txt")

            # Create concat file for ffmpeg
            with open(concat_file, 'w') as f:
                for seg in segments:
                    f.write(f"file '{seg}'\n")

            # Run ffmpeg to concatenate and convert to m4a
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", concat_file,
                "-c:a", "aac",
                "-b:a", "128k",
                "-vn",  # No video
                output_file
            ]

            print(f"Running: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

            if result.returncode != 0:
                print(f"ffmpeg error: {result.stderr}")
                raise RuntimeError(f"Failed to concatenate segments: {result.stderr}")

            # Cleanup segment files
            for seg in segments:
                try:
                    os.remove(seg)
                except:
                    pass
            try:
                os.remove(concat_file)
            except:
                pass

            file_size = os.path.getsize(output_file)

            metadata = {
                "id": media_id,
                "platform": "HLS",
                "file_size": file_size,
                "format": "m4a",
                "segments": len(segments)
            }

            print(f"Successfully created: {output_file} ({file_size} bytes) from {len(segments)} segments")
            return output_file, metadata

        else:
            # Single .ts file or m3u8 - use ffmpeg directly
            output_file = os.path.join(output_dir, f"{media_id}.m4a")

            cmd = [
                "ffmpeg", "-y",
                "-i", url,
                "-c:a", "aac",
                "-b:a", "128k",
                "-vn",
                output_file
            ]

            print(f"Running ffmpeg for HLS: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)

            if result.returncode != 0:
                raise RuntimeError(f"ffmpeg error: {result.stderr}")

            file_size = os.path.getsize(output_file)

            metadata = {
                "id": media_id,
                "platform": "HLS",
                "file_size": file_size,
                "format": "m4a"
            }

            return output_file, metadata

    @staticmethod
    def is_hls_url(url: str) -> bool:
        """Check if URL is an HLS stream"""
        return bool(re.search(r'\.(ts|m3u8)(\?|$)', url, re.IGNORECASE))

    @staticmethod
    async def download_spa_site(url: str, output_dir: str, platform_name: str) -> Tuple[str, dict]:
        """
        Download audio from SPA sites using headless browser

        Uses Playwright to extract media URLs from JavaScript-rendered pages

        Returns:
            Tuple of (audio_file_path, metadata)
        """
        from app.services.browser_extractor import get_browser_extractor

        print(f"[SPA] Extracting media URLs from {platform_name} page: {url}")

        extractor = get_browser_extractor()
        media_url = await extractor.extract_first_ts_url(url)

        if not media_url:
            raise RuntimeError(
                f"{platform_name}から音声URLを検出できませんでした。\n"
                f"ページに音声コンテンツがないか、まだ再生されていない可能性があります。"
            )

        print(f"[SPA] Found media URL: {media_url}")

        # Download using appropriate method
        if AudioDownloader.is_hls_url(media_url):
            return await AudioDownloader.download_hls_segments(media_url, output_dir)
        else:
            return await AudioDownloader.download_direct(media_url, output_dir)

    @staticmethod
    async def download(url: str, output_dir: str) -> Tuple[str, dict]:
        """
        Download audio from URL using yt-dlp or custom downloader

        Returns:
            Tuple of (audio_file_path, metadata)
        """
        if not AudioDownloader.validate_url(url):
            raise ValueError("Invalid URL format")

        platform_key, platform_name, needs_cookies, is_unsupported, is_direct, is_spa = AudioDownloader.detect_platform(url)

        # Check if platform is unsupported
        if is_unsupported:
            raise RuntimeError(
                f"{platform_name}は自動ダウンロードに対応していません。\n"
                f"音声ファイルをダウンロードしてから「音声ファイルをアップロード」機能を使ってください。"
            )

        # Handle SPA sites (UTAGE, etc.) using browser-based extraction
        if is_spa:
            return await AudioDownloader.download_spa_site(url, output_dir, platform_name)

        # Handle HLS streams (.ts, .m3u8)
        if AudioDownloader.is_hls_url(url):
            return await AudioDownloader.download_hls_segments(url, output_dir)

        # Handle direct audio file download
        if is_direct:
            return await AudioDownloader.download_direct(url, output_dir)

        media_id = AudioDownloader.extract_id(url)

        # Create output directory
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # Output filename template for yt-dlp
        output_template = os.path.join(output_dir, f"{media_id}.%(ext)s")
        output_file = os.path.join(output_dir, f"{media_id}.m4a")

        try:
            # Build yt-dlp command
            cmd = [
                "yt-dlp",
                "--no-warnings",
                "--extract-audio",
                "--audio-format", "m4a",
                "--output", output_template,
                # Add options to avoid 403 errors
                "--user-agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "--extractor-args", "youtube:player_client=android",
                url
            ]

            # Add cookies for Twitter/X
            if needs_cookies and os.path.exists(settings.TWITTER_COOKIE_FILE):
                cmd.extend(["--cookies", settings.TWITTER_COOKIE_FILE])
                print(f"Using cookies from: {settings.TWITTER_COOKIE_FILE}")
            elif needs_cookies:
                print("Warning: No cookie file found for Twitter/X. Download may fail.")

            print(f"Downloading from {platform_name}...")
            print(f"Running command: {' '.join(cmd)}")

            # Run the download command
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=14400  # 4 hours timeout
            )

            print(f"Return code: {result.returncode}")
            if result.stdout:
                print(f"STDOUT: {result.stdout}")
            if result.stderr:
                print(f"STDERR: {result.stderr}")

            if result.returncode != 0:
                error_msg = f"Download failed from {platform_name}.\n"

                if "ERROR" in result.stderr or "ERROR" in result.stdout:
                    error_msg += f"Error details: {result.stderr or result.stdout}\n"

                if "Unsupported URL" in result.stderr:
                    error_msg += "\nこのURLはyt-dlpでサポートされていません。音声ファイルを直接アップロードしてください。"
                elif "Sign in" in result.stderr or "login" in result.stderr.lower():
                    error_msg += "\nこのコンテンツには認証が必要です。Cookieの設定を確認してください。"
                elif "not available" in result.stderr.lower():
                    error_msg += "\nこのコンテンツは利用できません（削除された可能性があります）。"
                elif "Private" in result.stderr or "private" in result.stderr.lower():
                    error_msg += "\nこのコンテンツはプライベートです。"
                else:
                    error_msg += f"\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}"

                raise RuntimeError(error_msg)

            # Find the downloaded file
            possible_extensions = ['.m4a', '.mp3', '.webm', '.opus', '.aac', '.wav', '.ogg']
            actual_file = None

            for ext in possible_extensions:
                test_file = os.path.join(output_dir, f"{media_id}{ext}")
                if os.path.exists(test_file):
                    actual_file = test_file
                    break

            # Also check the directory for any audio files with the media_id
            if not actual_file and os.path.exists(output_dir):
                for file in os.listdir(output_dir):
                    if media_id in file and any(file.endswith(ext) for ext in possible_extensions):
                        actual_file = os.path.join(output_dir, file)
                        break

            if not actual_file:
                raise RuntimeError(
                    f"Download completed but audio file not found.\n"
                    f"Expected: {output_file}\n"
                    f"Directory contents: {os.listdir(output_dir) if os.path.exists(output_dir) else 'Directory does not exist'}"
                )

            # Get file metadata
            file_size = os.path.getsize(actual_file)

            metadata = {
                "id": media_id,
                "platform": platform_name,
                "file_size": file_size,
                "format": os.path.splitext(actual_file)[1][1:]  # Get extension without dot
            }

            print(f"Successfully downloaded: {actual_file} ({file_size} bytes)")

            return actual_file, metadata

        except subprocess.TimeoutExpired:
            raise RuntimeError("Download timeout - exceeded 4 hours limit")
        except Exception as e:
            raise RuntimeError(f"Download error: {str(e)}")


# Backward compatibility alias
SpaceDownloader = AudioDownloader
