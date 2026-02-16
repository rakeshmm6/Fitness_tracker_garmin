"""
Application configuration via environment variables.
Uses pydantic-settings for validation and .env file support.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # ── App ──────────────────────────────────────────
    APP_NAME: str = "VitalPulse"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"
    API_VERSION: str = "v1"

    # ── Database ─────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/vitalpulse"
    DB_ECHO: bool = False

    # ── Redis (optional) ─────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── JWT ──────────────────────────────────────────
    JWT_SECRET: str = "change-me-jwt-secret"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # ── Google OAuth ─────────────────────────────────
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/auth/google/callback"

    # ── Google Fit ───────────────────────────────────
    GOOGLE_FIT_BASE_URL: str = "https://www.googleapis.com/fitness/v1/users/me"
    GOOGLE_FIT_SCOPES: list[str] = [
        "https://www.googleapis.com/auth/fitness.activity.read",
        "https://www.googleapis.com/auth/fitness.body.read",
        "https://www.googleapis.com/auth/fitness.heart_rate.read",
        "https://www.googleapis.com/auth/fitness.sleep.read",
    ]

    # ── Sync ─────────────────────────────────────────
    SYNC_LOOKBACK_DAYS: int = 14
    BACKGROUND_SYNC_INTERVAL_HOURS: int = 24

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
