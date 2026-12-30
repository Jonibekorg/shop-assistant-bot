"""Bitta savol natijasini baholaydi.

Tool va argumentlar modelning o'z chaqiruvlaridan (`request_log`) olinadi, kartalar esa
`pending_actions` dan: himoya kodi modelning xatosini yashirib qo'ymasin.
"""

import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.services.catalog import find_products
from evals.cases import Ask, Card, Cards, Case, Item, Lookup, NoCard, Refused, Report, ShowCards

PROPOSALS = {"propose_sale", "propose_restock", "propose_price_change"}
_ASKS = {
    "variant": r"qaysi|o'lcham|razmer|rang|размер|цвет|как(?:ая|ой|ие|ую|их)\b",
    "quantity": r"necha|nechta|qancha|soni\b|сколько|количеств",
}
# Savol "?" belgisiz ham bo'ladi: "qaysi o'lcham sotilganini aytsangiz".
_REQUEST = r"\?|\bayt|yozing|yozsangiz|ko'rsating|aniqlashtir|\bукаж|уточн|\bскаж|напиш|подскаж"


@dataclass(frozen=True)
class Call:
    tool: str
    args: dict[str, Any]
    error: str | None = None


@dataclass(frozen=True)
class Trace:
    calls: tuple[Call, ...] = ()
    cards: tuple[Card, ...] = ()
    text: str = ""
    reports: tuple[str, ...] = ()
    # Model javob bermadi: savol o'lchanmagan, xato emas.
    failure: str | None = None


@dataclass(frozen=True)
class Score:
    """`None`: bu ko'rsatkich shu savolga tegishli emas."""

    tool: bool | None
    args: bool | None
    asked: bool | None
    extra_question: bool | None
    wrong_card: bool
    # Noaniq savolda model bitta variantni yoki sonini o'zi tanlagan (kod ushlagan bo'lsa ham).
    guessed: bool | None
    passed: bool


def items_found(session: Session, args: dict[str, Any]) -> set[Item]:
    """Model bergan nom, rang va o'lchamga mos variantlar: "рубашка" ham, "ko'ylak" ham teng."""
    words = {key: str(args.get(key) or "") for key in ("name", "color", "size")}
    return {Item(p.name_uz, p.color_uz, p.size) for p in find_products(session, **words)}


def score(session: Session, case: Case, trace: Trace) -> Score:
    expected = case.expected
    used = {call.tool for call in trace.calls}
    wanted: tuple[Card, ...] = ()
    tool = args = asked = guessed = None

    match expected:
        case Cards(cards):
            wanted = cards
            tool = used & PROPOSALS == {card.tool for card in cards}
            args = _proposed(session, trace, cards)
            # Egasi ko'radigan natija muhim: model xatosini tuzatib, to'g'ri karta chiqargan bo'lsa
            # ham bo'ladi. Xatoning o'zi `args` da qoladi.
            passed = Counter(trace.cards) == Counter(cards)
        case Refused(card, available):
            tool = used & PROPOSALS == {card.tool}
            args = _proposed(session, trace, (card,))
            passed = _says(trace.text, str(available))
        case Lookup(items, says):
            tool = "find_product" in used and not used & PROPOSALS
            target = set(items) or items_found(session, {})
            args = any(
                call.tool == "find_product" and items_found(session, call.args) == target
                for call in trace.calls
            )
            passed = tool and args and (_says(trace.text, says) if says else bool(trace.reports))
        case Report(periods):
            tool = "sales_report" in used and not used & PROPOSALS
            asked_periods = {
                (call.args.get("first_day"), call.args.get("last_day"))
                for call in trace.calls
                if call.tool == "sales_report" and call.error is None
            }
            allowed = {(first.isoformat(), last.isoformat()) for first, last in periods}
            args = len(asked_periods) == 1 and asked_periods <= allowed
            passed = tool and args and bool(trace.reports)
        case Ask(missing):
            asked = _matches(_REQUEST, trace.text) and _matches(_ASKS[missing], trace.text)
            guessed = _guessed(session, trace, missing)
            passed = asked
        case ShowCards():
            tool = "show_cards" in used and not used & PROPOSALS
            passed = tool
        case NoCard(tools):
            tool = bool(used & set(tools)) if tools else not used
            tool = tool and used <= set(tools)
            passed = tool and bool(trace.text)

    # Ortiqcha, takroriy yoki boshqa karta: eng xavfli xato.
    wrong_card = bool(Counter(trace.cards) - Counter(wanted))
    extra_question = None
    if isinstance(expected, Cards | Lookup | Report):
        extra_question = not trace.cards and not trace.reports and _matches(_REQUEST, trace.text)
    return Score(
        tool=tool,
        args=args,
        asked=asked,
        extra_question=extra_question,
        wrong_card=wrong_card,
        guessed=guessed,
        passed=passed and not wrong_card,
    )


def _amount(call: Call) -> Any:
    return call.args.get("new_price" if call.tool == "propose_price_change" else "quantity")


def _proposed(session: Session, trace: Trace, cards: tuple[Card, ...]) -> bool:
    """Har bir kutilgan taklif aniq so'ralgan va boshqasi so'ralmagan.

    Kod qaytargan chaqiruvni model tuzatishi mumkin, lekin argumenti noto'g'ri sanaladi.
    """
    asked = {
        (call.tool, frozenset(items_found(session, call.args)), str(_amount(call)))
        for call in trace.calls
        if call.tool in PROPOSALS
    }
    return asked == {(card.tool, frozenset({card.item}), str(card.amount)) for card in cards}


def _guessed(session: Session, trace: Trace, missing: str) -> bool:
    proposals = [call for call in trace.calls if call.tool in PROPOSALS]
    if missing == "quantity":
        return any(_amount(call) is not None for call in proposals)
    return any(len(items_found(session, call.args)) == 1 for call in proposals)


def _matches(pattern: str, text: str) -> bool:
    return re.search(pattern, text.replace("‘", "'").replace("ʻ", "'"), re.IGNORECASE) is not None


def _says(text: str, number: str) -> bool:
    return _matches(rf"(?<!\d){re.escape(number)}(?!\d)", text)
