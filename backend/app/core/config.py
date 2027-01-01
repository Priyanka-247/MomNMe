"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent
IS_VERCEL = bool(os.getenv("VERCEL"))
DEFAULT_STORAGE_DIR = "/tmp/private_storage" if IS_VERCEL else str(BASE_DIR / "private_storage")
DEFAULT_DB_URL = (
    "sqlite:////tmp/momnme_dev.db"
    if IS_VERCEL
    else f"sqlite:///{(BASE_DIR / 'momnme_dev.db').as_posix()}"
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "production" if IS_VERCEL else "development"
    APP_NAME: str = "MomNMe!"
    API_PREFIX: str = "/api/v1"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173"
    SECRET_KEY: str = "momnme-dev-secret-change-in-production-32bytes"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days for local dev convenience

    # Database: Supabase PostgreSQL in prod, writable /tmp SQLite fallback on Vercel if unset
    DATABASE_URL: str = DEFAULT_DB_URL

    # Supabase (Central Backend)
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    SUPABASE_STORAGE_BUCKET: str = "medical-documents"

    # Gemini AI Orchestrator
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # Firebase Cloud Messaging
    FIREBASE_CREDENTIALS_PATH: str = ""
    FIREBASE_PROJECT_ID: str = ""

    # Redis / Celery (optional in local dev)
    REDIS_URL: str = ""
    CELERY_BROKER_URL: str = ""
    CELERY_RESULT_BACKEND: str = ""

    # File Storage
    MAX_UPLOAD_SIZE_MB: int = 15
    PRIVATE_STORAGE_DIR: str = DEFAULT_STORAGE_DIR

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        vercel_url = os.getenv("VERCEL_URL")
        if vercel_url:
            origins.append(f"https://{vercel_url}")
        return list(dict.fromkeys(origins))

    @property
    def is_supabase_configured(self) -> bool:
        return bool(self.SUPABASE_URL and self.SUPABASE_ANON_KEY)

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.GEMINI_API_KEY)

    @property
    def is_fcm_configured(self) -> bool:
        return bool(self.FIREBASE_CREDENTIALS_PATH and os.path.exists(self.FIREBASE_CREDENTIALS_PATH))


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    Path(settings.PRIVATE_STORAGE_DIR).mkdir(parents=True, exist_ok=True)
    return settings
