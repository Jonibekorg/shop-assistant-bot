"""Har bir so'rovda bot kaliti va Telegram ID tekshiriladi."""

import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import APIKeyHeader

from app.config import Settings

MIN_SECRET_LENGTH = 32

_secret_header = APIKeyHeader(name="X-API-Secret", scheme_name="ApiSecret", auto_error=False)
_telegram_header = APIKeyHeader(name="X-Telegram-Id", scheme_name="TelegramId", auto_error=False)


def check_settings(settings: Settings) -> None:
    """Himoyasiz API ishga tushmasin: bo'sh kalit bo'sh sarlavhaga teng bo'lib qolardi."""
    if len(settings.api_secret.get_secret_value()) < MIN_SECRET_LENGTH:
        raise RuntimeError(f"API_SECRET kamida {MIN_SECRET_LENGTH} belgi bo'lishi kerak (.env)")
    if not settings.allowed_telegram_ids:
        raise RuntimeError("ALLOWED_TELEGRAM_IDS bo'sh (.env)")


def authorized_telegram_id(
    request: Request,
    secret: Annotated[str | None, Depends(_secret_header)],
    telegram_id: Annotated[str | None, Depends(_telegram_header)],
) -> int:
    settings: Settings = request.app.state.settings
    expected = settings.api_secret.get_secret_value()
    # Baytlar: compare_digest ASCII bo'lmagan matnda xato beradi.
    if not secrets.compare_digest((secret or "").encode(), expected.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "API kaliti noto'g'ri")
    for allowed in settings.allowed_telegram_ids:
        if telegram_id == str(allowed):
            return allowed
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu foydalanuvchiga ruxsat yo'q")


TelegramId = Annotated[int, Depends(authorized_telegram_id)]
