"""Savollarni haqiqiy agent orqali test bazasida o'tkazadi."""

import time
from collections.abc import Sequence
from datetime import UTC, datetime

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.agent.loop import AgentReply, handle_message
from app.config import ROOT
from app.db.models import Base, ChatMessage, PendingAction, Product, RequestLog
from app.db.seed import seed_products
from app.llm.base import ChatModel, LLMError
from evals.cache import CachedClient
from evals.cases import TODAY, Card, Case, Item
from evals.score import Call, Trace

# Bepul limit daqiqasiga taxminan 15 ta so'rov.
SECONDS_PER_CALL = 4.2


def prepare_database(url: str) -> Engine:
    """Test bazasini tozalab, namuna mahsulotlar bilan to'ldiradi."""
    config = Config(ROOT / "alembic.ini")
    config.attributes["url"] = url
    command.upgrade(config, "head")
    engine = create_engine(url)
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with Session(engine) as session, session.begin():
        session.execute(text(f"TRUNCATE {tables} RESTART IDENTITY"))
        seed_products(session)
    return engine


def run_cases(
    engine: Engine, model: ChatModel, client: CachedClient, cases: Sequence[Case]
) -> list[tuple[Case, Trace]]:
    """Har savolga alohida Telegram ID: suhbatlar va ochiq kartalar aralashmasin.

    Limit tugasa, qolgan savollar o'lchanmay qoladi va natijada shunday ko'rinadi.
    """
    traces = []
    for number, case in enumerate(cases, start=1):
        if client.stop_reason:
            traces.append((case, Trace(failure=client.stop_reason)))
            continue
        calls, started = client.calls, time.monotonic()
        traces.append((case, run_case(engine, model, case, telegram_id=number)))
        # Sikl ichida kutilmaydi: agentning o'z vaqt chegarasi bor.
        pause = (client.calls - calls) * SECONDS_PER_CALL - (time.monotonic() - started)
        if number < len(cases) and pause > 0:
            time.sleep(pause)
    return traces


def run_case(engine: Engine, model: ChatModel, case: Case, *, telegram_id: int) -> Trace:
    factory = sessionmaker(engine)
    with factory.begin() as session:
        for owner, bot in case.history:
            for role, content in (("user", owner), ("assistant", bot)):
                session.add(ChatMessage(telegram_id=telegram_id, role=role, content=content))
                session.flush()
    try:
        reply = handle_message(factory, model, telegram_id=telegram_id, text=case.text, today=TODAY)
    except LLMError as error:
        reply = AgentReply(f"({error})", (), ())
    with factory() as session:
        return _trace(session, telegram_id, reply)


def _trace(session: Session, telegram_id: int, reply: AgentReply) -> Trace:
    rows = session.scalars(
        select(RequestLog).filter_by(telegram_id=telegram_id).order_by(RequestLog.id)
    ).all()
    proposed = session.execute(
        select(PendingAction, Product)
        .join(Product)
        .where(PendingAction.telegram_id == telegram_id)
        .order_by(PendingAction.id)
    ).all()
    return Trace(
        calls=tuple(
            Call(row.tool_name, row.arguments or {}, row.error) for row in rows if row.tool_name
        ),
        cards=tuple(
            Card(
                f"propose_{action.type}",
                Item(product.name_uz, product.color_uz, product.size),
                action.quantity if action.new_price is None else action.new_price,
            )
            for action, product in proposed
        ),
        text=reply.text,
        reports=reply.reports,
        # Tool'siz qatordagi xato: model javob bermagan. Karta chiqqan bo'lsa, agent buni yutadi.
        failure=next((row.error for row in rows if row.error and not row.tool_name), None),
    )


def now_text() -> str:
    return f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC"
