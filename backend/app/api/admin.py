from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
import os
import tempfile
from pathlib import Path
from app.core.config import settings

router = APIRouter(prefix="/admin", tags=["admin"])


class CookieStatus(BaseModel):
    configured: bool
    valid: Optional[bool] = None
    auth_token_present: bool = False
    ct0_present: bool = False
    error: Optional[str] = None


def load_netscape_cookies(cookie_file: str) -> dict:
    """
    Load cookies from Netscape format file

    Returns dict with cookie names as keys and values as values
    """
    cookies = {}

    if not os.path.exists(cookie_file):
        return cookies

    with open(cookie_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            # Skip comments and empty lines
            if not line or line.startswith('#'):
                continue

            # Netscape format: domain, flag, path, secure, expiration, name, value
            parts = line.split('\t')
            if len(parts) >= 7:
                cookie_name = parts[5]
                cookie_value = parts[6]
                cookies[cookie_name] = cookie_value

    return cookies


def validate_netscape_cookies(cookies: dict) -> None:
    """
    Validate that required cookies are present

    Raises ValueError if validation fails
    """
    required = ['auth_token', 'ct0']
    missing = [c for c in required if c not in cookies]

    if missing:
        raise ValueError(f"Missing required cookies: {', '.join(missing)}")

    # Basic validation - check they're not empty
    for cookie_name in required:
        if not cookies[cookie_name] or cookies[cookie_name].strip() == '':
            raise ValueError(f"Cookie '{cookie_name}' is empty")


@router.get("/cookies/status", response_model=CookieStatus)
async def get_cookie_status():
    """Check the status of Twitter/X cookies"""

    if not os.path.exists(settings.TWITTER_COOKIE_FILE):
        return CookieStatus(
            configured=False,
            valid=False,
            error="Cookie file not found"
        )

    try:
        cookies = load_netscape_cookies(settings.TWITTER_COOKIE_FILE)

        auth_token_present = "auth_token" in cookies
        ct0_present = "ct0" in cookies

        try:
            validate_netscape_cookies(cookies)
            return CookieStatus(
                configured=True,
                valid=True,
                auth_token_present=auth_token_present,
                ct0_present=ct0_present
            )
        except ValueError as e:
            return CookieStatus(
                configured=True,
                valid=False,
                auth_token_present=auth_token_present,
                ct0_present=ct0_present,
                error=str(e)
            )
    except Exception as e:
        return CookieStatus(
            configured=True,
            valid=False,
            error=f"Failed to load cookies: {str(e)}"
        )


@router.post("/cookies/upload")
async def upload_cookies(file: UploadFile = File(...)):
    """
    Upload Twitter/X cookies file in Netscape format

    This endpoint allows administrators to upload a cookie file
    containing auth_token and ct0 values.
    """

    # Verify file type
    if not file.filename.endswith('.txt'):
        raise HTTPException(
            status_code=400,
            detail="Cookie file must be a .txt file"
        )

    temp_path = None

    try:
        # Read uploaded file
        content = await file.read()
        content_str = content.decode('utf-8')

        # Save to temporary file for validation (unique name)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as tmp:
            tmp.write(content_str)
            temp_path = tmp.name

        # Validate cookies
        cookies = load_netscape_cookies(temp_path)
        validate_netscape_cookies(cookies)

        # If validation passes, save to actual location
        cookie_dir = os.path.dirname(settings.TWITTER_COOKIE_FILE)
        Path(cookie_dir).mkdir(parents=True, exist_ok=True)

        with open(settings.TWITTER_COOKIE_FILE, 'w', encoding='utf-8') as f:
            f.write(content_str)

        # Set secure permissions
        os.chmod(settings.TWITTER_COOKIE_FILE, 0o600)

        return JSONResponse(
            status_code=200,
            content={
                "message": "Cookies uploaded and validated successfully",
                "auth_token": "present" if "auth_token" in cookies else "missing",
                "ct0": "present" if "ct0" in cookies else "missing",
                "cookie_count": len(cookies)
            }
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid cookie file: {str(e)}"
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Permission error: Cannot write to {settings.TWITTER_COOKIE_FILE}. Error: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process cookie file: {type(e).__name__}: {str(e)}"
        )
    finally:
        # Cleanup temporary file
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception as e:
                print(f"Warning: Failed to cleanup temp file {temp_path}: {e}")


class CookieText(BaseModel):
    content: str


@router.post("/cookies/text")
async def set_cookies_from_text(data: CookieText):
    """
    Set Twitter/X cookies from text content

    Accepts Netscape format cookie text directly via API
    """

    temp_path = None

    try:
        # Save to temporary file for validation (unique name)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as tmp:
            tmp.write(data.content)
            temp_path = tmp.name

        # Validate cookies
        cookies = load_netscape_cookies(temp_path)
        validate_netscape_cookies(cookies)

        # If validation passes, save to actual location
        cookie_dir = os.path.dirname(settings.TWITTER_COOKIE_FILE)
        Path(cookie_dir).mkdir(parents=True, exist_ok=True)

        with open(settings.TWITTER_COOKIE_FILE, 'w', encoding='utf-8') as f:
            f.write(data.content)

        # Set secure permissions
        os.chmod(settings.TWITTER_COOKIE_FILE, 0o600)

        return JSONResponse(
            status_code=200,
            content={
                "message": "Cookies configured successfully",
                "auth_token": "present" if "auth_token" in cookies else "missing",
                "ct0": "present" if "ct0" in cookies else "missing",
                "cookie_count": len(cookies)
            }
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid cookie format: {str(e)}"
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Permission error: Cannot write to {settings.TWITTER_COOKIE_FILE}. Error: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to set cookies: {type(e).__name__}: {str(e)}"
        )
    finally:
        # Cleanup temporary file
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception as e:
                print(f"Warning: Failed to cleanup temp file {temp_path}: {e}")


@router.delete("/cookies")
async def delete_cookies():
    """Delete current Twitter/X cookies"""

    try:
        if os.path.exists(settings.TWITTER_COOKIE_FILE):
            # Clear the file content instead of deleting (file is mounted in Docker)
            with open(settings.TWITTER_COOKIE_FILE, 'w', encoding='utf-8') as f:
                f.write('')
            return JSONResponse(
                status_code=200,
                content={"message": "Cookies deleted successfully"}
            )
        else:
            return JSONResponse(
                status_code=200,
                content={"message": "No cookies to delete"}
            )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete cookies: {str(e)}"
        )


# Gemini API Key Management

GEMINI_API_KEY_FILE = "/data/gemini_api_key.txt"


class GeminiKeyStatus(BaseModel):
    configured: bool
    valid: Optional[bool] = None
    key_preview: Optional[str] = None
    error: Optional[str] = None


class GeminiKeyText(BaseModel):
    api_key: str


def load_gemini_api_key() -> Optional[str]:
    """Load Gemini API key from file"""
    if not os.path.exists(GEMINI_API_KEY_FILE):
        return None

    try:
        with open(GEMINI_API_KEY_FILE, 'r', encoding='utf-8') as f:
            key = f.read().strip()
            return key if key else None
    except Exception:
        return None


def validate_gemini_api_key(api_key: str) -> None:
    """
    Validate Gemini API key format

    Raises ValueError if validation fails
    """
    if not api_key or not api_key.strip():
        raise ValueError("API key cannot be empty")

    # Basic format check - Gemini keys typically start with "AIza"
    if not api_key.startswith("AIza"):
        raise ValueError("Invalid API key format (should start with 'AIza')")

    if len(api_key) < 20:
        raise ValueError("API key is too short")


@router.get("/gemini-key/status", response_model=GeminiKeyStatus)
async def get_gemini_key_status():
    """Check the status of Gemini API key"""

    api_key = load_gemini_api_key()

    if not api_key:
        return GeminiKeyStatus(
            configured=False,
            valid=False,
            error="API key not configured"
        )

    try:
        validate_gemini_api_key(api_key)
        # Show preview (first 10 chars + ... + last 4 chars)
        preview = f"{api_key[:10]}...{api_key[-4:]}" if len(api_key) > 14 else "****"

        return GeminiKeyStatus(
            configured=True,
            valid=True,
            key_preview=preview
        )
    except ValueError as e:
        return GeminiKeyStatus(
            configured=True,
            valid=False,
            error=str(e)
        )


@router.post("/gemini-key")
async def set_gemini_key(data: GeminiKeyText):
    """
    Set Gemini API key

    This endpoint allows administrators to configure the Gemini API key
    """

    try:
        # Validate API key
        validate_gemini_api_key(data.api_key)

        # Save to file
        api_key_dir = os.path.dirname(GEMINI_API_KEY_FILE)
        Path(api_key_dir).mkdir(parents=True, exist_ok=True)

        with open(GEMINI_API_KEY_FILE, 'w', encoding='utf-8') as f:
            f.write(data.api_key.strip())

        # Set secure permissions
        os.chmod(GEMINI_API_KEY_FILE, 0o600)

        # Preview
        preview = f"{data.api_key[:10]}...{data.api_key[-4:]}" if len(data.api_key) > 14 else "****"

        return JSONResponse(
            status_code=200,
            content={
                "message": "Gemini API key configured successfully",
                "key_preview": preview
            }
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid API key: {str(e)}"
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Permission error: Cannot write to {GEMINI_API_KEY_FILE}. Error: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to set API key: {type(e).__name__}: {str(e)}"
        )


@router.delete("/gemini-key")
async def delete_gemini_key():
    """Delete current Gemini API key"""

    try:
        if os.path.exists(GEMINI_API_KEY_FILE):
            # Clear the file content instead of deleting (file is mounted in Docker)
            with open(GEMINI_API_KEY_FILE, 'w', encoding='utf-8') as f:
                f.write('')
            return JSONResponse(
                status_code=200,
                content={"message": "Gemini API key deleted successfully"}
            )
        else:
            return JSONResponse(
                status_code=200,
                content={"message": "No API key to delete"}
            )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete API key: {str(e)}"
        )
