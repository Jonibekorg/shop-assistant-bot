"""Soxta Telegram → haqiqiy dispatcher → haqiqiy API → test bazasi. Faqat model soxta."""

import asyncio

import httpx2
import pytest
from aiogram.exceptions import TelegramBadRequest, TelegramNetworkError
from aiogram.methods import AnswerCallbackQuery, EditMessageText, SendMessage
from aiogram.test import Blueprint
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.api.main import create_app
from app.config import Settings
from app.db.models import PendingAction, Sale
from app.llm.base import LLMError, ModelReply, ToolCall
from app.llm.fake import FakeModel
from bot import handlers
from bot.api import ShopApi
from bot.config import BotSettings, check_settings
from bot.handlers import create_dispatcher

pytestmark = pytest.mark.anyio

SECRET = "test-kalit-" + "x" * 32
OWNER, STRANGER = 101, 999


@pytest.fixture
def anyio_backend():
    return "asyncio"


class Network(httpx2.ASGITransport):
    """API bilan aloqa. `error` qo'yilsa, so'rov yetib boradi, javobi esa yo'qoladi."""

    error = None
    requests = 0

    async def handle_async_request(self, request):
        self.requests += 1
        response = await super().handle_async_request(request)
        if self.error:
            raise self.error
        return response


@pytest.fixture
def model():
    return FakeModel()


@pytest.fixture
def network(clean_engine, model):
    settings = Settings(
        _env_file=None, database_url="x", api_secret=SECRET, allowed_telegram_ids=str(OWNER)
    )
    app = create_app(settings, sessionmaker(clean_engine), model)
    return Network(app, raise_app_exceptions=False)


@pytest.fixture
def bot_blueprint():
    blueprint = Blueprint()
    owner = blueprint.add_user("Egasi", id=OWNER)
    stranger = blueprint.add_user("Begona", id=STRANGER)
    blueprint.add_private_chat(owner)
    blueprint.add_private_chat(stranger)
    blueprint.add_group("Guruh", id=-500, members={owner: "member", stranger: "member"})
    return blueprint


@pytest.fixture
def bot_dispatcher(network):
    return create_dispatcher(ShopApi("http://api", SECRET, network), frozenset({OWNER}))


def sale(quantity=2, **fields):
    arguments = {"name": "ko'ylak", "color": "ko'k", "size": "M", "quantity": quantity} | fields
    return ModelReply(tool_calls=(ToolCall("c1", "propose_sale", arguments),))


TEXT = "2 ta ko'k ko'ylak M sotildi"


@pytest.fixture
def card(bot_user, bot_chat, model, make_product):
    """Egasi gap yozdi va karta oldi."""

    async def card():
        product = make_product(stock=10, price=150_000)
        model.replies = [sale(), ModelReply(text="Kartani tekshiring.")]
        await bot_user.send(TEXT)
        return product, bot_chat.messages[-1]

    return card


def buttons(message):
    rows = message.reply_markup.inline_keyboard if message.reply_markup else []
    return {button.text: button.callback_data for row in rows for button in row}


def count_sales(session):
    session.expire_all()
    return session.scalar(select(func.count()).select_from(Sale))


async def test_sale_from_message_to_confirmed_card(card, bot_user, bot_chat, bot_env, session):
    product, message = await card()
    assert bot_chat.messages[-2].text == "Kartani tekshiring."
    assert "300 000 so'm" in message.text
    assert list(buttons(message)) == ["✅ Tasdiqlash", "❌ Rad etish"]
    assert count_sales(session) == 0

    await bot_user.click(buttons(message)["✅ Tasdiqlash"])

    edited = bot_chat.messages[-1]
    assert edited.message_id == message.message_id
    assert "✅ Tasdiqlandi va yozildi" in edited.text
    assert buttons(edited) == {}
    assert bot_env.calls.count(AnswerCallbackQuery) == 1
    assert count_sales(session) == 1
    session.refresh(product)
    assert product.stock == 8


async def test_reject(card, bot_user, bot_chat, session):
    _, message = await card()
    await bot_user.click(buttons(message)["❌ Rad etish"])
    assert "Rad etildi" in bot_chat.messages[-1].text
    assert buttons(bot_chat.messages[-1]) == {}
    assert count_sales(session) == 0


async def test_double_press_writes_once(card, bot_user, bot_chat, bot_env, session):
    """Ikkinchi bosish karta tahrirlanmasdan oldin yuborilgan: ikkalasi ham API'ga boradi."""
    _, message = await card()
    data = buttons(message)["✅ Tasdiqlash"]
    bot_env.on(EditMessageText).raises(TelegramBadRequest, "Bad Request: message is not modified")
    before = len(bot_chat.messages)

    await asyncio.gather(bot_user.click(data), bot_user.click(data))

    assert count_sales(session) == 1
    assert len(bot_chat.messages) == before
    assert bot_env.calls.count(AnswerCallbackQuery) == 2


async def test_lost_answer_keeps_buttons_and_second_press_is_safe(
    card, bot_user, bot_chat, bot_env, network, session
):
    _, message = await card()
    data = buttons(message)["✅ Tasdiqlash"]
    network.error = httpx2.ReadTimeout("test")
    await bot_user.click(data)

    # Sotuv yozilgan, lekin bot buni bilmaydi: "yozilmadi" ham, "yozildi" ham demaydi.
    assert count_sales(session) == 1
    assert bot_env.calls.last(AnswerCallbackQuery).text == handlers.UNKNOWN_RESULT
    assert buttons(bot_chat.messages[-1])

    network.error = None
    await bot_user.click(data)
    assert "✅ Tasdiqlandi" in bot_chat.messages[-1].text
    assert count_sales(session) == 1


async def test_result_is_shown_when_the_card_cannot_be_edited(card, bot_user, bot_chat, bot_env):
    _, message = await card()
    bot_env.on(EditMessageText).raises(TelegramBadRequest, "Bad Request: message can't be edited")
    await bot_user.click(buttons(message)["✅ Tasdiqlash"])
    assert bot_chat.messages[-1].message_id != message.message_id
    assert "✅ Tasdiqlandi" in bot_chat.messages[-1].text


async def test_result_is_shown_in_the_alert_as_a_last_resort(card, bot_user, bot_env):
    _, message = await card()
    for method in (EditMessageText, SendMessage):
        bot_env.on(method).raises(TelegramNetworkError, "uzildi")
    await bot_user.click(buttons(message)["✅ Tasdiqlash"])
    answer = bot_env.calls.last(AnswerCallbackQuery)
    assert answer.show_alert and "✅ Tasdiqlandi" in answer.text


async def test_unknown_action(card, bot_user, bot_env, session):
    _, message = await card()
    session.delete(session.scalars(select(PendingAction)).one())
    session.commit()
    await bot_user.click(buttons(message)["✅ Tasdiqlash"])
    assert bot_env.calls.last(AnswerCallbackQuery).text == handlers.NOT_FOUND


async def test_card_is_sent_again_after_a_network_error(card, bot_env):
    bot_env.on(SendMessage).raises(TelegramNetworkError, "uzildi", times=1)
    _, message = await card()
    assert buttons(message)


async def test_strangers_and_groups_are_ignored(card, bot_env, network):
    _, message = await card()
    calls, requests = len(bot_env.calls), network.requests
    data = buttons(message)["✅ Tasdiqlash"]

    await bot_env.user(STRANGER).send("salom")
    await bot_env.user(STRANGER).send("/start")
    await bot_env.user(OWNER).in_(-500).send("/start")
    assert (len(bot_env.calls), network.requests) == (calls, requests)

    # Karta boshqa chatga tushib qolsa ham, bosish API'ga yetmaydi.
    for user, chat in ((STRANGER, STRANGER), (STRANGER, -500), (OWNER, -500)):
        await bot_env.bot.send_message(chat, "karta", reply_markup=message.reply_markup)
        await bot_env.user(user).in_(chat).click(data)
    assert network.requests == requests
    assert bot_env.calls.count(AnswerCallbackQuery) == 0


async def test_messages_of_one_owner_are_answered_in_order(
    bot_env, bot_user, bot_chat, model, make_product
):
    """Ikkinchi gap birinchisining javobidan keyin modelga boradi va uni tarixda ko'radi."""
    make_product()
    model.replies = [ModelReply(text="Qaysi o'lcham?"), sale(5), ModelReply(text="")]
    await asyncio.gather(bot_user.send("5 ta ko'k ko'ylak sotildi"), bot_user.send("M"))
    assert [m.text for m in model.requests[1].messages] == [
        "5 ta ko'k ko'ylak sotildi",
        "Qaysi o'lcham?",
        "M",
    ]
    assert buttons(bot_chat.messages[-1])


@pytest.mark.parametrize(
    ("text", "reply", "error", "answer"),
    [
        ("salom", LLMError("429"), None, handlers.BUSY),
        ("salom", ModelReply(text="Salom"), httpx2.ConnectError("test"), handlers.BUSY),
        ("a" * 1001, None, None, handlers.TOO_LONG),
        ("/start", None, None, handlers.HELP),
        ("/narsa", None, None, handlers.HELP),
        # HTML yoki markdown deb o'qilmaydi.
        ("salom", ModelReply(text="<b> *5 & 6"), None, "<b> *5 & 6"),
    ],
)
async def test_plain_answers(bot_user, bot_chat, model, network, text, reply, error, answer):
    model.replies = [reply] if reply else []
    network.error = error
    await bot_user.send(text)
    assert bot_chat.messages[-1].text == answer


async def test_long_answer_is_split(bot_user, bot_chat, model):
    model.replies = [ModelReply(text="a" * 5000)]
    await bot_user.send("salom")
    assert [len(m.text) for m in bot_chat.messages[-2:]] == [4000, 1000]


async def test_edited_and_media_messages(bot_user, bot_chat, bot_env, model, network):
    model.replies = [ModelReply(text="ok")]
    await bot_user.send("salom")
    requests = network.requests
    await bot_user.edit(bot_chat.messages[0], "2 ta")
    assert bot_env.calls.last(SendMessage).text == handlers.EDITED
    await bot_user.send(fields={"location": {"latitude": 41.3, "longitude": 69.2}})
    assert bot_env.calls.last(SendMessage).text == handlers.TEXT_ONLY
    assert network.requests == requests


@pytest.mark.parametrize("empty", ["bot_token", "api_secret", "allowed_telegram_ids"])
def test_bot_does_not_start_with_empty_settings(empty):
    fields = {"bot_token": "1:x", "api_secret": SECRET, "allowed_telegram_ids": "1"}
    check_settings(BotSettings(_env_file=None, **fields))
    with pytest.raises(RuntimeError, match=empty.upper()):
        check_settings(BotSettings(_env_file=None, **fields | {empty: ""}))
