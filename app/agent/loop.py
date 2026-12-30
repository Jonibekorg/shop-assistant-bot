"""Tool calling sikli: model tool so'raydi, kod bajaradi, natija modelga qaytadi.

Modelni kutish paytida bazada ochiq tranzaksiya yo'q: har bir tool, log va tarix o'zining
qisqa tranzaksiyasida yoziladi.
"""

import re
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import Row, select
from sqlalchemy.orm import Session, sessionmaker

from app.agent.prompt import build_prompt
from app.agent.tools import STOCK_NOTE, TOOL_SPECS, Outcome, Turn, run_tool
from app.db.models import ActionStatus, ChatMessage, RequestLog
from app.llm.base import (
    AssistantText,
    ChatModel,
    LLMError,
    Message,
    ModelReply,
    ToolResult,
    UserText,
)
from app.services.actions import action_states
from app.services.reports import shop_today

MAX_STEPS = 6
MAX_CALLS_PER_STEP = 10
MAX_SECONDS = 60
HISTORY_MESSAGES = 6
# Kechagi savolga bugungi "M" javob bo'lib qolmasin.
HISTORY_AGE = timedelta(hours=1)

# Tarixga kod qo'shadigan izoh shu bilan boshlanadi.
NOTE_PREFIX = "(ilova:"
_ACTION_NOTE = re.compile(r"(?:(?<=: )|(?<=; ))#(\d+) ")
_STATES = {
    ActionStatus.PENDING: "hali tasdiqlanmagan",
    ActionStatus.CONFIRMED: "tasdiqlangan va yozilgan",
    ActionStatus.REJECTED: "rad etilgan",
    ActionStatus.EXPIRED: "muddati o'tgan, yozilmagan",
    ActionStatus.FAILED: "tasdiqlangan, lekin yozilmagan",
}

UNFINISHED = "So'rovni oxirigacha bajara olmadim. Qisqaroq qilib qayta yozing."
PARTIAL = "Hozircha tayyor bo'lgani shu. Yana so'raganingiz bo'lsa, qayta yozing."
EMPTY = "Tushunmadim. Boshqacha qilib yozib ko'ring."


@dataclass(frozen=True)
class AgentReply:
    # `text` ni model yozadi. Hisobot va takliflar kartasini kod bazadan chiqaradi.
    text: str
    reports: tuple[str, ...]
    action_ids: tuple[int, ...]


def handle_message(
    session_factory: sessionmaker[Session],
    model: ChatModel,
    *,
    telegram_id: int,
    text: str,
    today: date | None = None,
) -> AgentReply:
    """Xabarga javob beradi. Hech narsa tayyor bo'lmasdan model ishlamasa, `LLMError` chiqadi.

    `today` faqat baholashda beriladi: sana o'zgarsa, kesh va kutilgan davrlar eskiradi.
    """
    history = _load_history(session_factory, telegram_id)
    past, handled, owner_words = _split_handled(history)
    turn = Turn(telegram_id, owner_words=[*owner_words, text])
    messages: list[Message] = [*past, UserText(text)]
    system = build_prompt(today or shop_today(), handled)

    answer = _run_steps(session_factory, model, turn, system, messages, text)
    if answer is None:
        answer = PARTIAL if _has_results(turn) else UNFINISHED
    elif not answer and not _has_results(turn):
        answer = EMPTY
    _save_history(session_factory, turn, text, answer)
    return AgentReply(answer, tuple(turn.reports), tuple(turn.action_ids))


def _without_notes(text: str) -> str:
    """Model tarixdagi izohni ko'chirib yozishi mumkin: egasi uni ko'rmasin."""
    return "\n".join(line for line in text.splitlines() if NOTE_PREFIX not in line).strip()


def _has_results(turn: Turn) -> bool:
    return bool(turn.action_ids or turn.reports)


def _run_steps(
    session_factory: sessionmaker[Session],
    model: ChatModel,
    turn: Turn,
    system: str,
    messages: list[Message],
    text: str,
) -> str | None:
    """Modelning yakuniy matni. `None`: sikl oxiriga yetmadi."""
    started = time.monotonic()
    for _ in range(MAX_STEPS):
        if time.monotonic() - started > MAX_SECONDS:
            break
        step_started = time.monotonic()
        try:
            reply = model.generate(system=system, messages=messages, tools=TOOL_SPECS)
        except LLMError as error:
            _log(session_factory, turn, text, step_started, error=str(error))
            # Tayyor taklif yo'qolmasin: egasi kartani ko'radi, qolganini qayta yozadi.
            if _has_results(turn):
                return None
            raise
        model_done = time.monotonic()
        if not reply.tool_calls:
            _log(session_factory, turn, text, step_started, model_done, reply)
            return _without_notes(reply.text)

        messages.append(reply)
        outcomes = []
        for number, call in enumerate(reply.tool_calls):
            if number < MAX_CALLS_PER_STEP:
                with session_factory.begin() as session:
                    outcome = run_tool(session, turn, call.name, call.arguments)
            else:
                outcome = Outcome({"error": "too_many_calls"}, error="too_many_calls")
            outcomes.append(outcome)
            messages.append(
                ToolResult(call.id, call.name, outcome.as_json(), outcome.error is not None)
            )
        _log(session_factory, turn, text, step_started, model_done, reply, outcomes)
    return None


def _log(
    session_factory: sessionmaker[Session],
    turn: Turn,
    text: str,
    started: float,
    model_done: float | None = None,
    reply: ModelReply | None = None,
    outcomes: list[Outcome] | None = None,
    error: str | None = None,
) -> None:
    """Har tool chaqiruviga bitta qator, tool bo'lmasa `tool_name` bo'sh bitta qator.

    Model vaqti va tokenlari faqat birinchi qatorda: ustun yig'indisi to'g'ri chiqsin.
    """
    duration = round(((model_done or time.monotonic()) - started) * 1000)
    rows = [
        RequestLog(tool_name=call.name, arguments=call.arguments, error=outcome.error)
        for call, outcome in zip(reply.tool_calls if reply else (), outcomes or (), strict=True)
    ] or [RequestLog(error=error)]
    rows[0].duration_ms = duration
    if reply:
        rows[0].input_tokens = reply.input_tokens
        rows[0].output_tokens = reply.output_tokens
    for row in rows:
        row.telegram_id = turn.telegram_id
        row.request_text = text
    with session_factory.begin() as session:
        session.add_all(rows)


def _load_history(
    session_factory: sessionmaker[Session], telegram_id: int
) -> list[UserText | AssistantText]:
    with session_factory() as session:
        rows = session.execute(
            select(ChatMessage.role, ChatMessage.content)
            .where(
                ChatMessage.telegram_id == telegram_id,
                ChatMessage.created_at > datetime.now(UTC) - HISTORY_AGE,
            )
            .order_by(ChatMessage.id.desc())
            .limit(HISTORY_MESSAGES)
        ).all()
        contents = _with_states(session, telegram_id, rows)
    return [
        UserText(content) if role == "user" else AssistantText(content)
        for role, content in reversed(contents)
    ]


def _with_states(
    session: Session, telegram_id: int, rows: Sequence[Row[tuple[str, str]]]
) -> list[tuple[str, str]]:
    """Izohdagi "#id" o'rniga taklifning hozirgi holatini qo'yadi.

    Yozilgan paytdagi holat saqlansa, model tasdiqlangan kartani hali ochiq deb o'ylab,
    xuddi shunday ikkinchi sotuvda tool chaqirmasdan "tugmani bosing" derdi.
    """
    # Egasining gapi va modelning matni tegilmaydi, faqat kod yozgan izoh.
    parts = [
        (role, *(content.partition(NOTE_PREFIX) if role == "assistant" else (content, "", "")))
        for role, content in rows
    ]
    ids = {int(id) for *_, note in parts for id in _ACTION_NOTE.findall(note)}
    states = action_states(session, telegram_id=telegram_id, action_ids=ids) if ids else {}

    def state(match: re.Match[str]) -> str:
        return f"{_STATES[states[int(match[1])]]}: "

    return [
        (role, answer + prefix + _ACTION_NOTE.sub(state, note))
        for role, answer, prefix, note in parts
    ]


def _note_items(note: str) -> list[str]:
    return note.strip().removeprefix("ko'rsatildi: ").split("; ")


def _split_handled(
    history: list[UserText | AssistantText],
) -> tuple[list[UserText | AssistantText], list[str], list[str]]:
    """Karta yoki hisobot chiqqan savol-javoblarni suhbatdan ajratadi.

    Ular suhbatda qolsa, model o'zining "tugmani bosing" degan javobiga taqlid qilib,
    keyingi so'rovda tool chaqirmasdan ham shunday yozadi va karta chiqmaydi. Kartadan
    oldingi suhbat ham ko'chadi: undagi "qaysi o'lcham?" savoliga javob berib bo'lingan.

    Uchinchi qiymat: egasining hali yakunlanmagan so'rovga oid gaplari. Bot javobi kirmaydi:
    "M, L yoki XL?" deb sanagani egasi "M" deganini anglatmaydi.
    """
    messages: list[UserText | AssistantText] = []
    handled: list[str] = []
    owner_words: list[str] = []
    for message in history:
        answer, prefix, note = message.text.partition(NOTE_PREFIX)
        if isinstance(message, UserText) or not prefix:
            messages.append(message)
            if isinstance(message, UserText):
                owner_words.append(message.text)
            continue
        for earlier in messages:
            speaker = "owner wrote" if isinstance(earlier, UserText) else "you answered"
            handled.append(f"{speaker}: {earlier.text!r}")
        messages.clear()
        shown = f"app {note.strip().removesuffix(')')}"
        # Karta bilan birga savol ham berilgan bo'lsa, so'rovning bir qismi hali ochiq.
        if "?" in answer:
            shown = f"you answered: {answer.strip()!r}; {shown}"
        else:
            # "Kartaga qarang" degan matn berilmaydi: model unga taqlid qilib, tool chaqirmaydi.
            # Qoldiq ro'yxati esa so'rovni yakunlamaydi: undan keyin o'lcham aytilishi mumkin.
            if not all(item.startswith(STOCK_NOTE) for item in _note_items(note)):
                owner_words.clear()
        handled.append(shown)
    return messages, handled, owner_words


def _save_history(
    session_factory: sessionmaker[Session], turn: Turn, text: str, answer: str
) -> None:
    lines = [answer] if answer else []
    if turn.notes:
        lines.append(f"{NOTE_PREFIX} ko'rsatildi: {'; '.join(turn.notes)})")
    with session_factory.begin() as session:
        for role, content in (("user", text), ("assistant", "\n".join(lines))):
            session.add(ChatMessage(telegram_id=turn.telegram_id, role=role, content=content))
            session.flush()
