import os
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    BOT_TOKEN: str = ""
    WEBAPP_URL: str = "http://localhost:8000"
    BOT_MODE: str = "polling"  # "polling" | "webhook" | "disabled"
    WEBHOOK_SECRET: str = "change-me-webhook-secret"

    DATABASE_URL: str = "sqlite+aiosqlite:///./venstocoin.db"
    REDIS_URL: str = ""

    ADMIN_IDS: str = ""
    ADMIN_SECRET: str = "change-me-admin-secret"

    OFFICIAL_CHANNEL_ID: str = "@venstogram"
    OFFICIAL_CHANNEL_URL: str = "https://t.me/venstogram"
    VENSTOGRAM_BOT_URL: str = "https://t.me/venstogrambot"
    INSTAGRAM_URL: str = "https://www.instagram.com/venstogram"
    MONTHLY_GIFT_GOAL: int = 1_000_000

    VENSTOGRAM_API_URL: str = "https://venstogram.uz"
    VENSTOGRAM_API_SECRET: str = ""
    VENSTOGRAM_MOCK_MODE: bool = True

    DEV_ALLOW_UNSAFE_INIT_DATA: bool = False
    INIT_DATA_MAX_AGE_SECONDS: int = 86400

    # Game tuning
    DEFAULT_MAX_ENERGY: int = 1000
    DEFAULT_ENERGY_REGEN_PER_SEC: float = 1.0
    DEFAULT_TAP_POWER: int = 1
    MAX_TAPS_PER_SECOND: float = 22.0
    MAX_TAPS_PER_BATCH: int = 150
    REFERRAL_SIGNUP_BONUS: int = 3500
    REFERRAL_TAP_PERCENT: float = 0.10

    # FOMO background sweep interval in seconds
    FOMO_SWEEP_INTERVAL_SECONDS: int = 300

    @property
    def admin_id_set(self) -> set[int]:
        ids: set[int] = set()
        for chunk in self.ADMIN_IDS.split(","):
            chunk = chunk.strip()
            if chunk.isdigit():
                ids.add(int(chunk))
        return ids

    @property
    def async_database_url(self) -> str:
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        if url.startswith("postgresql://") and "+asyncpg" not in url:
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

    @property
    def normalized_webapp_url(self) -> str:
        url = self.WEBAPP_URL.strip().rstrip("/")
        render_url = os.environ.get("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
        if render_url and (
            not url
            or "your-app.onrender.com" in url
            or url.startswith("http://localhost")
            or url.startswith("http://127.0.0.1")
        ):
            return render_url
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
