"""Sozlamalar `.env` dan yoki muhit o'zgaruvchilaridan o'qiladi."""

from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent
SHOP_TZ = ZoneInfo("Asia/Tashkent")


class Settings(BaseSettings):
    # `.env` da keyingi bosqichlarning kalitlari ham bor: ular e'tiborsiz qoldiriladi
    # va xato matnida qiymatlar ko'rsatilmaydi.
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: str
    test_database_url: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
