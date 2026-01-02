import google.generativeai as genai
from typing import List, Dict
from pathlib import Path
import time
import mimetypes
from app.core.config import settings
from app.schemas.job import TranscriptSegment


def get_audio_mime_type(file_path: str) -> str:
    """
    音声ファイルのMIMEタイプを判定

    Args:
        file_path: 音声ファイルのパス

    Returns:
        MIME type文字列（例: "audio/mp4", "audio/mpeg"）

    Raises:
        ValueError: サポートされていないファイル形式
    """
    # mimetypesライブラリで判定
    mime_type, _ = mimetypes.guess_type(file_path)

    # 失敗時は拡張子マッピングを使用
    if mime_type is None:
        ext = Path(file_path).suffix.lower()
        mime_map = {
            '.m4a': 'audio/mp4',
            '.mp3': 'audio/mpeg',
            '.wav': 'audio/wav',
            '.aac': 'audio/aac',
            '.flac': 'audio/flac',
            '.ogg': 'audio/ogg'
        }
        mime_type = mime_map.get(ext)

    if mime_type is None:
        raise ValueError(f"Unsupported audio format: {Path(file_path).suffix}")

    return mime_type


class AudioTranscriber:
    """Audio transcription using Google Gemini API"""

    def __init__(self):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        # Use gemini-2.5-flash (latest stable model for audio transcription)
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    async def transcribe(self, audio_file_path: str) -> tuple[List[TranscriptSegment], Dict]:
        """
        Transcribe audio file to text using Gemini API

        Returns:
            Tuple of (transcript_segments, metadata)
        """
        if not Path(audio_file_path).exists():
            raise FileNotFoundError(f"Audio file not found: {audio_file_path}")

        try:
            # Detect MIME type
            mime_type = get_audio_mime_type(audio_file_path)
            print(f"Detected MIME type: {mime_type}")

            # Upload the audio file to Gemini
            print(f"Uploading audio file to Gemini: {audio_file_path}")
            audio_file = genai.upload_file(path=audio_file_path, mime_type=mime_type)

            # Wait for file to be processed
            while audio_file.state.name == "PROCESSING":
                print("Waiting for audio file to be processed...")
                time.sleep(2)
                audio_file = genai.get_file(audio_file.name)

            if audio_file.state.name == "FAILED":
                raise RuntimeError("Audio file processing failed")

            print(f"Audio file processed successfully: {audio_file.uri}")

            # Create transcription prompt
            prompt = """
            この音声ファイルを文字起こししてください。
            以下の形式で出力してください：

            [00:00:00] 最初の発言内容
            [00:00:15] 次の発言内容
            [00:00:30] さらに続く発言内容

            タイムスタンプは概算で構いません。発言の内容を正確に文字起こしすることを優先してください。
            """

            # Generate transcription
            print("Generating transcription with Gemini...")
            response = self.model.generate_content([audio_file, prompt])

            # Parse the response
            transcript_text = response.text
            print(f"Transcription received: {len(transcript_text)} characters")

            # Parse segments from the response
            segments = self._parse_transcript(transcript_text)

            # Get file metadata
            file_size = Path(audio_file_path).stat().st_size

            metadata = {
                "language": "ja",  # Assuming Japanese, could be detected
                "duration": 0,  # Gemini doesn't provide duration directly
                "segments_count": len(segments),
                "file_size": file_size
            }

            # Clean up uploaded file
            try:
                genai.delete_file(audio_file.name)
                print(f"Deleted uploaded file: {audio_file.name}")
            except Exception as e:
                print(f"Warning: Failed to delete uploaded file: {e}")

            return segments, metadata

        except ValueError as e:
            # ファイル形式エラー
            raise ValueError(f"Unsupported audio format: {str(e)}")
        except Exception as e:
            # その他のエラー
            error_msg = f"Gemini transcription error: {str(e)}"
            print(f"ERROR: {error_msg}")
            raise RuntimeError(error_msg)

    def _parse_transcript(self, transcript_text: str) -> List[TranscriptSegment]:
        """
        Parse transcript text into segments with timestamps

        Expected format:
        [00:00:00] Text content
        [00:01:30] More text content
        """
        segments = []
        lines = transcript_text.strip().split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Try to parse timestamp
            if line.startswith('[') and ']' in line:
                try:
                    # Extract timestamp and text
                    end_bracket = line.index(']')
                    timestamp = line[1:end_bracket]
                    text = line[end_bracket + 1:].strip()

                    if text:
                        segments.append(TranscriptSegment(
                            timestamp=timestamp,
                            text=text
                        ))
                except (ValueError, IndexError):
                    # If parsing fails, treat the whole line as text
                    if segments:
                        # Append to last segment
                        segments[-1].text += " " + line
                    else:
                        # Create first segment with default timestamp
                        segments.append(TranscriptSegment(
                            timestamp="00:00:00",
                            text=line
                        ))
            else:
                # Line without timestamp, append to previous segment
                if segments:
                    segments[-1].text += " " + line
                else:
                    # Create first segment with default timestamp
                    segments.append(TranscriptSegment(
                        timestamp="00:00:00",
                        text=line
                    ))

        # If no segments were parsed, create a single segment with the entire text
        if not segments and transcript_text.strip():
            segments.append(TranscriptSegment(
                timestamp="00:00:00",
                text=transcript_text.strip()
            ))

        return segments

    @staticmethod
    def _format_timestamp(seconds: float) -> str:
        """Format seconds to HH:MM:SS"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    @staticmethod
    def save_transcript(segments: List[TranscriptSegment], output_path: str, format: str = "txt") -> str:
        """
        Save transcript to file

        Args:
            segments: List of transcript segments
            output_path: Output file path (without extension)
            format: 'txt' or 'srt'

        Returns:
            Path to saved file
        """
        if format == "txt":
            file_path = f"{output_path}.txt"
            with open(file_path, "w", encoding="utf-8") as f:
                for segment in segments:
                    f.write(f"[{segment.timestamp}] {segment.text}\n")
        elif format == "srt":
            file_path = f"{output_path}.srt"
            with open(file_path, "w", encoding="utf-8") as f:
                for idx, segment in enumerate(segments, 1):
                    # SRT format requires start and end times
                    # For simplicity, we'll use the segment start time
                    f.write(f"{idx}\n")
                    f.write(f"{segment.timestamp},000 --> {segment.timestamp},999\n")
                    f.write(f"{segment.text}\n\n")
        else:
            raise ValueError(f"Unsupported format: {format}")

        return file_path
