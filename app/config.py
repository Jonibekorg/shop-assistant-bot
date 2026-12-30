"""Sozlamalar `.env` dan yoki muhit o'zgaruvchilaridan o'qiladi."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy import make_url

ROOT = Path(__file__).resolve().parent.parent
SHOP_TZ = ZoneInfo("Asia/Tashkent")


class AccessSettings(BaseSettings):
    """API va bot uchun umumiy: ikkalasi ham ruxsatni bir xil ro'yxatdan tekshiradi."""

    # `.env` da keyingi bosqichlarning kalitlari ham bor: ular e'tiborsiz qoldiriladi
    # va xato matnida qiymatlar ko'rsatilmaydi.
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    # Migratsiya va testlar bularsiz ham ishlaydi, API va bot esa bo'sh bo'lsa ishga tushmaydi.
    api_secret: SecretStr = SecretStr("")
    # NoDecode: qiymat JSON emas, "1,2" ko'rinishida yoziladi.
    allowed_telegram_ids: Annotated[frozenset[int], NoDecode] = frozenset()

    @field_validator("allowed_telegram_ids", mode="before")
    @classmethod
    def _split_ids(cls, value: object) -> object:
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return value


class Settings(AccessSettings):
    database_url: str
    test_database_url: str | None = None

    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-3.1-flash-lite"


def require_test_database(settings: Settings) -> str:
    """Test va baholash jadvallarni tozalaydi: asosiy bazaga hech qachon ulanmasin."""
    if not settings.test_database_url:
        raise ValueError("TEST_DATABASE_URL .env da yozilmagan")
    name = make_url(settings.test_database_url).database or ""
    if not name.endswith("_test") or name == make_url(settings.database_url).database:
        raise ValueError("Test bazasining nomi `_test` bilan tugashi kerak")
    return settings.test_database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
