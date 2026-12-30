"""Ishga tushirish: `python -m bot`. API alohida ishlab turishi kerak."""

import asyncio
import logging

from aiogram import Bot

from bot.api import ShopApi
from bot.config import BotSettings, check_settings
from bot.handlers import create_dispatcher


async def main() -> None:
    settings = BotSettings()
    check_settings(settings)
    async with ShopApi(settings.api_base_url, settings.api_secret.get_secret_value()) as api:
        dispatcher = create_dispatcher(api, settings.allowed_telegram_ids)
        bot = Bot(settings.bot_token.get_secret_value())
        await dispatcher.start_polling(bot, allowed_updates=dispatcher.resolve_used_update_types())


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    # Har so'rovga bitta qator yozadi, foydasi yo'q.
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
