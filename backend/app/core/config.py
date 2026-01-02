from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # API Settings
    API_V1_STR: str = "/api"
    PROJECT_NAME: str = "X Space Transcriber"

    # CORS
    ALLOWED_ORIGINS: list = ["http://localhost:3002", "http://frontend:3000"]

    # Google Gemini
    GEMINI_API_KEY_FILE: str = "/data/gemini_api_key.txt"

    @property
    def GEMINI_API_KEY(self) -> str:
        """Load Gemini API key from file or environment variable"""
        # Try loading from file first
        if os.path.exists(self.GEMINI_API_KEY_FILE):
            try:
                with open(self.GEMINI_API_KEY_FILE, 'r', encoding='utf-8') as f:
                    key = f.read().strip()
                    if key:
                        return key
            except Exception:
                pass

        # Fall back to environment variable
        return os.getenv('GEMINI_API_KEY', 'dummy-key-replace-with-real-gemini-key')

    # Twitter/X Cookies (required for twspace_dl)
    TWITTER_COOKIE_FILE: str = "/data/twitter_cookies.txt"

    # Redis
    REDIS_URL: str = "redis://redis:6379/0"

    # Database
    POSTGRES_USER: str = "xspace"
    POSTGRES_PASSWORD: str = "xspace_password"
    POSTGRES_DB: str = "xspace_db"
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    # File Storage
    FILE_STORAGE_PATH: str = "/data/files"
    FILE_RETENTION_HOURS: int = 24
    MAX_FILE_SIZE_MB: int = 500

    # Processing
    MAX_CONCURRENT_JOBS: int = 5
    RATE_LIMIT_PER_MINUTE: int = 10

    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
