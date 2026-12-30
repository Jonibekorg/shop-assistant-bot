"""Bot sozlamalari. Baza manzili va Gemini kaliti botga kerak emas."""

from pydantic import SecretStr

from app.config import AccessSettings


class BotSettings(AccessSettings):
    bot_token: SecretStr = SecretStr("")
    api_base_url: str = "http://127.0.0.1:8000"


def check_settings(settings: BotSettings) -> None:
    """Bo'sh ro'yxat bilan bot hech kimga javob bermasdi, sababi esa ko'rinmasdi."""
    if not settings.bot_token.get_secret_value():
        raise RuntimeError("BOT_TOKEN bo'sh (.env)")
    if not settings.api_secret.get_secret_value():
        raise RuntimeError("API_SECRET bo'sh (.env)")
    if not settings.allowed_telegram_ids:
        raise RuntimeError("ALLOWED_TELEGRAM_IDS bo'sh (.env)")
