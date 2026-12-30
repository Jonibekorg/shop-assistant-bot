"""Xabar va tugmalarni API'ga uzatadi. Biznes qoidasi bu yerda yo'q."""

import asyncio
import logging
from collections import defaultdict

from aiogram import Dispatcher, F, Router
from aiogram.enums import ChatType
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest, TelegramNetworkError
from aiogram.filters.callback_data import CallbackData
from aiogram.types import (
    CallbackQuery,
    InaccessibleMessage,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from aiogram.utils.chat_action import ChatActionSender

from bot.api import Action, ApiError, Press, ShopApi

logger = logging.getLogger(__name__)

# Telegram chegarasi 4096, emoji ikki belgi sanaladi.
MAX_TEXT = 4000
MAX_ALERT = 200

HELP = """\
Do'kon yordamchisi. Oddiy gap bilan yozing, o'zbekcha yoki ruscha:

• 2 ta ko'k ko'ylak M sotildi
• 10 ta sharf keldi
• Kepka narxi 60 ming bo'ldi
• Сколько осталось белых футболок?
• Bugun qancha savdo bo'ldi?

Sotuv, kirim va yangi narx siz tugma bilan tasdiqlagandan keyingina yoziladi."""
TEXT_ONLY = "Hozircha faqat matnli xabarni tushunaman."
EDITED = "Tahrirlangan xabarni o'qimayman. Tuzatishni yangi xabar qilib yozing."
BUSY = "Yordamchi hozir javob bera olmayapti, birozdan keyin qayta yozing."
TOO_LONG = "Xabar juda uzun. 1000 belgidan oshirmay, qisqaroq yozing."
UNKNOWN_RESULT = (
    "Serverdan javob kelmadi, natija noma'lum. Tugmani qayta bosing: amal ikki marta yozilmaydi."
)
NOT_FOUND = "Bu taklif topilmadi. Xabarni qayta yozing."


class ActionButton(CallbackData, prefix="action"):
    press: Press
    action_id: int


def create_dispatcher(api: ShopApi, allowed_ids: frozenset[int]) -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher.include_routers(_owner_router(api, allowed_ids), _stranger_router())
    return dispatcher


def _owner_router(api: ShopApi, allowed_ids: frozenset[int]) -> Router:
    router = Router(name="owner")
    # Guruhda ishlamaydi: narx va savdoni boshqa a'zolar ham ko'rib qolardi.
    allowed = F.from_user.id.in_(allowed_ids)
    router.message.filter(allowed, F.chat.type == ChatType.PRIVATE)
    router.edited_message.filter(allowed, F.chat.type == ChatType.PRIVATE)
    router.callback_query.filter(allowed, F.message.chat.type == ChatType.PRIVATE)

    # aiogram xabarlarni parallel ishlaydi: ketma-ket yozilgan "5 ta ko'ylak" va "M"
    # tarixga ham shu tartibda tushsin. Tugmalar bu navbatni kutmaydi.
    locks: defaultdict[int, asyncio.Lock] = defaultdict(asyncio.Lock)

    @router.message(F.text.startswith("/"))
    async def show_help(message: Message) -> None:
        await message.answer(HELP)

    @router.message(F.text)
    async def ask(message: Message) -> None:
        async with locks[message.from_user.id]:
            await _ask(api, message)

    @router.message()
    async def refuse_media(message: Message) -> None:
        await message.answer(TEXT_ONLY)

    @router.edited_message()
    async def refuse_edit(message: Message) -> None:
        await message.answer(EDITED)

    @router.callback_query(ActionButton.filter())
    async def decide(callback: CallbackQuery, callback_data: ActionButton) -> None:
        await _decide(api, callback, callback_data)

    return router


def _stranger_router() -> Router:
    """Begonaga javob berilmaydi, lekin egasi o'z ID'sini logdan topa oladi."""
    router = Router(name="stranger")

    @router.message()
    @router.callback_query()
    async def ignore(event: Message | CallbackQuery) -> None:
        user_id = event.from_user.id if event.from_user else None
        logger.warning("Xizmat qilinmadi: telegram_id=%s (ruxsat yo'q yoki guruh)", user_id)

    return router


async def _ask(api: ShopApi, message: Message) -> None:
    try:
        async with ChatActionSender.typing(chat_id=message.chat.id, bot=message.bot):
            reply = await api.send_message(message.from_user.id, message.text)
    except ApiError as error:
        logger.warning("Xabarga javob olinmadi: %s", error)
        await message.answer(TOO_LONG if error.status == 422 else BUSY)
        return
    for text in (reply.text, *reply.reports):
        for start in range(0, len(text), MAX_TEXT):
            await _send(message, text[start : start + MAX_TEXT])
    for action in reply.actions:
        await _send(message, action.text, _buttons(action))


async def _decide(api: ShopApi, callback: CallbackQuery, button: ActionButton) -> None:
    try:
        action = await api.decide(callback.from_user.id, button.action_id, button.press)
    except ApiError as error:
        logger.warning("Taklif %s: %s bajarilmadi: %s", button.action_id, button.press, error)
        # Tugmalar joyida qoladi: qayta bosish zararsiz.
        await _notify(callback, NOT_FOUND if error.status == 404 else UNKNOWN_RESULT)
        return
    # Amal shu paytda yozilgan bo'lishi mumkin: Telegram xatosi natijani yashirmasin.
    shown = await _replace_card(callback, action)
    await _notify(callback, None if shown else action.text)


async def _replace_card(callback: CallbackQuery, action: Action) -> bool:
    """Karta o'rniga natijani qo'yadi, tugmalar yo'qoladi."""
    card = callback.message
    try:
        if not isinstance(card, InaccessibleMessage):
            try:
                await card.edit_text(action.text, reply_markup=_buttons(action))
                return True
            except TelegramBadRequest as error:
                # Tugma ikki marta bosildi, natija allaqachon ko'rinib turibdi.
                if "message is not modified" in error.message:
                    return True
        await card.answer(action.text, reply_markup=_buttons(action))
        return True
    except TelegramAPIError as error:
        logger.warning("Taklif %s natijasi chatda ko'rsatilmadi: %s", action.id, error)
        return False


async def _notify(callback: CallbackQuery, text: str | None) -> None:
    try:
        await callback.answer(text and text[:MAX_ALERT], show_alert=text is not None)
    except TelegramAPIError as error:
        # Masalan, bot o'chiq paytda bosilgan tugma: javob muddati o'tgan.
        logger.warning("Tugmaga javob ketmadi: %s", error)


async def _send(message: Message, text: str, markup: InlineKeyboardMarkup | None = None) -> None:
    """Bittasi ketmasa ham, qolgan kartalar egasiga yetib borsin."""
    try:
        try:
            await message.answer(text, reply_markup=markup)
        except TelegramNetworkError:
            # Karta ikki marta chiqib qolsa ham zararsiz: taklif bitta.
            await message.answer(text, reply_markup=markup)
    except TelegramAPIError as error:
        logger.error("Xabar yuborilmadi: %s", error)


def _buttons(action: Action) -> InlineKeyboardMarkup | None:
    if action.status != "pending":
        return None
    row = [
        InlineKeyboardButton(
            text=text, callback_data=ActionButton(press=press, action_id=action.id).pack()
        )
        for text, press in (("✅ Tasdiqlash", "confirm"), ("❌ Rad etish", "reject"))
    ]
    return InlineKeyboardMarkup(inline_keyboard=[row])
