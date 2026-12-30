"""Model chaqira oladigan 6 ta tool.

Hech biri `products`, `sales` yoki `stock_movements` ga yozmaydi: takliflar
`pending_actions` ga tushadi. Karta va hisobot matni modelga berilmaydi, uni egasiga
kod ko'rsatadi.
"""

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy.orm import Session

from app.agent.grounding import ambiguous_variants
from app.db.models import ActionType, PendingAction, Product
from app.llm.base import ToolSpec
from app.services import actions
from app.services.cards import product_label, report_text, stock_text
from app.services.catalog import find_products, similar_names
from app.services.errors import InsufficientStock, SamePrice, ShopError
from app.services.reports import sales_report

MAX_PRODUCTS = 30
# Tarixdagi izoh: ro'yxat egasining boshlagan so'rovini yakunlamaydi (loop.py).
STOCK_NOTE = "qoldiq ro'yxati"
MAX_REPORT_DAYS = 366


class _Args(BaseModel):
    # Noma'lum maydon (masalan, model o'ylab topgan narx) jimgina tashlab yuborilmaydi.
    model_config = ConfigDict(extra="forbid", strict=True)


_NAME = (
    "Product name in dictionary form (singular, nominative), Uzbek or Russian: ko'ylak, футболка"
)
_COLOR = "Color in dictionary form: ko'k, белый. Empty if the owner did not say it."
_SIZE = "Size: M, XL, 32. Empty if the owner did not say it."


class FindProduct(_Args):
    name: str = Field("", max_length=100, description=_NAME + ". Empty to search by color or size.")
    color: str = Field("", max_length=50, description=_COLOR)
    size: str = Field("", max_length=20, description=_SIZE)


class _Proposal(_Args):
    name: str = Field(min_length=1, max_length=100, description=_NAME)
    color: str = Field("", max_length=50, description=_COLOR)
    size: str = Field("", max_length=20, description=_SIZE)


class ProposeQuantity(_Proposal):
    quantity: int = Field(description="Number of pieces, exactly as the owner said")


class ProposePrice(_Proposal):
    new_price: int = Field(description="New price of one piece in so'm: 150 ming = 150000")


class ReportPeriod(_Args):
    first_day: date = Field(description="First day, YYYY-MM-DD")
    last_day: date = Field(description="Last day inclusive, YYYY-MM-DD")

    @model_validator(mode="after")
    def _check_period(self) -> "ReportPeriod":
        if self.first_day > self.last_day:
            raise ValueError("first_day must not be after last_day")
        if (self.last_day - self.first_day).days >= MAX_REPORT_DAYS:
            raise ValueError(f"period must be at most {MAX_REPORT_DAYS} days")
        if self.last_day == date.max:
            raise ValueError("last_day is too far")
        return self


@dataclass
class Turn:
    """Bitta xabarga javob berish davomida yig'iladigan natijalar."""

    telegram_id: int
    # Egasining shu so'rovga oid gaplari: o'lcham va rang shu yerda aytilgan bo'lishi kerak.
    owner_words: Sequence[str]
    action_ids: list[int] = field(default_factory=list)
    reports: list[str] = field(default_factory=list)
    # Tarixga yoziladigan qisqa izohlar: model keyingi xabarda nima taklif qilganini bilsin.
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Outcome:
    content: dict[str, Any]
    error: str | None = None

    def as_json(self) -> str:
        return json.dumps(self.content, ensure_ascii=False)


def _error(code: str, **details: Any) -> Outcome:
    return Outcome({"error": code, **details}, error=code)


def _variant(product: Product) -> dict[str, Any]:
    return {
        "name_uz": product.name_uz,
        "name_ru": product.name_ru,
        "color_uz": product.color_uz,
        "color_ru": product.color_ru,
        "size": product.size,
        "price": product.price,
        "stock": product.stock,
    }


def _variants(products: Sequence[Product]) -> list[dict[str, Any]]:
    return [_variant(product) for product in products[:MAX_PRODUCTS]]


def _find_product(session: Session, turn: Turn, args: FindProduct) -> Outcome:
    products = find_products(session, name=args.name, color=args.color, size=args.size)
    if not products:
        return _not_found(session, args.name)
    shown = {}
    if len(products) > 1:
        # Model "ro'yxat quyida" deb yozib, ro'yxatning o'zini tashlab ketadi: uni kod chiqaradi.
        text = stock_text(products)
        if text not in turn.reports:
            turn.reports.append(text)
            asked = " ".join(filter(str.strip, (args.name, args.color, args.size)))
            turn.notes.append(f"{STOCK_NOTE} ({asked or 'butun ombor'})")
        shown["instruction"] = (
            "The app shows the owner this list with sizes, stock and prices below your answer."
            " Do not repeat it: answer the question in one sentence."
        )
    return Outcome(
        {
            **shown,
            "products": _variants(products),
            "matches": len(products),
            # Yig'indini kod hisoblaydi, model qo'shmasin.
            "total_stock": sum(product.stock for product in products),
        }
    )


def _not_found(session: Session, name: str) -> Outcome:
    same_name = find_products(session, name=name) if name.strip() else []
    if not same_name and (similar := similar_names(session, name)):
        return _error(
            "not_found",
            similar_names=similar,
            instruction="If the owner clearly misspelled one of similar_names, call the tool again"
            " with that name. Otherwise ask the owner which product they mean.",
        )
    return _error("not_found", other_variants=_variants(same_name))


def _choose(
    session: Session, turn: Turn, args: _Proposal
) -> tuple[Product, None] | tuple[None, Outcome]:
    """Bitta aniq mahsulot yoki modelga nima deb so'rash kerakligi."""
    found = find_products(session, name=args.name, color=args.color, size=args.size)
    if not found:
        return None, _not_found(session, args.name)
    if len(found) == 1:
        product = found[0]
        same_name = [
            other
            for other in find_products(session, name=product.name_uz)
            if other.name_uz == product.name_uz
        ]
        found = ambiguous_variants(product, same_name, turn.owner_words)
        if len(found) == 1:
            return product, None
    return None, _error(
        "ambiguous",
        instruction="Nothing was proposed. Ask the owner which one they mean.",
        variants=_variants(found),
    )


def _remember(turn: Turn, action: PendingAction, note: str, product: Product) -> None:
    turn.action_ids.append(action.id)
    # Tarix o'qilganda "#id" o'rniga taklifning o'sha paytdagi holati qo'yiladi.
    turn.notes.append(f"#{action.id} {note}: {product_label(product)}")


def _propose(
    session: Session,
    turn: Turn,
    args: _Proposal,
    type: ActionType,
    create: Callable[..., PendingAction],
    note: str,
    **fields: int,
) -> Outcome:
    product, problem = _choose(session, turn, args)
    if product is None:
        return problem
    # Ikkita bir xil karta tasdiqlansa, amal ikki marta yoziladi: eskisi qayta ko'rsatiladi.
    existing = actions.find_open_action(
        session, telegram_id=turn.telegram_id, type=type, product=product, **fields
    )
    if existing:
        if existing.id not in turn.action_ids:
            _remember(turn, existing, note, product)
        return Outcome(
            {
                "status": "already_waiting",
                "product": product_label(product),
                "instruction": "The same proposal already waits for confirmation; its card is"
                " shown again. If the owner means one more such action, they should press the"
                " button first and then write again.",
            }
        )
    try:
        action = create(session, telegram_id=turn.telegram_id, product_id=product.id, **fields)
    except InsufficientStock as error:
        return _error("insufficient_stock", available=error.available)
    except SamePrice as error:
        return _error("same_price", current_price=error.price)
    _remember(turn, action, note, product)
    return Outcome(
        {
            "status": "waiting_for_confirmation",
            "product": product_label(product),
            "instruction": "The owner sees a card with buttons. Nothing is recorded yet.",
        }
    )


def _propose_sale(session: Session, turn: Turn, args: ProposeQuantity) -> Outcome:
    note = f"sotuv, {args.quantity} dona"
    return _propose(
        session, turn, args, ActionType.SALE, actions.propose_sale, note, quantity=args.quantity
    )


def _propose_restock(session: Session, turn: Turn, args: ProposeQuantity) -> Outcome:
    note = f"kirim, {args.quantity} dona"
    return _propose(
        session,
        turn,
        args,
        ActionType.RESTOCK,
        actions.propose_restock,
        note,
        quantity=args.quantity,
    )


def _propose_price_change(session: Session, turn: Turn, args: ProposePrice) -> Outcome:
    note = f"yangi narx {args.new_price}"
    return _propose(
        session,
        turn,
        args,
        ActionType.PRICE_CHANGE,
        actions.propose_price_change,
        note,
        new_price=args.new_price,
    )


def _show_cards(session: Session, turn: Turn, args: FindProduct) -> Outcome:
    product_ids = None
    if args.name.strip() or args.color.strip() or args.size.strip():
        found = find_products(session, name=args.name, color=args.color, size=args.size)
        product_ids = [product.id for product in found]
    recent = actions.recent_actions(session, telegram_id=turn.telegram_id, product_ids=product_ids)
    if not recent:
        return _error("no_recent_cards")
    turn.action_ids.extend(action.id for action in recent if action.id not in turn.action_ids)
    turn.notes.append("so'nggi kartalar holati")
    # Holat modelga berilmaydi: u "yozilmadi" deb adashsa, egasi sotuvni ikki marta yozadi.
    return Outcome(
        {
            "status": "shown_to_owner",
            "cards": len(recent),
            "instruction": "The app shows these cards with their real state below your answer.",
        }
    )


def _sales_report(session: Session, turn: Turn, args: ReportPeriod) -> Outcome:
    report = sales_report(session, args.first_day, args.last_day)
    turn.reports.append(report_text(report))
    turn.notes.append(f"savdo hisoboti {args.first_day} – {args.last_day}")
    return Outcome({"status": "shown_to_owner", "has_sales": bool(report.lines)})


@dataclass(frozen=True)
class _Tool:
    args: type[_Args]
    run: Callable[[Session, Turn, Any], Outcome]
    description: str


_TOOLS = {
    "find_product": _Tool(
        FindProduct,
        _find_product,
        "Look up products, prices and stock. Read-only. total_stock is already summed."
        " If several variants match, the app also shows the owner their list."
        " All fields empty means the whole shop.",
    ),
    "sales_report": _Tool(
        ReportPeriod,
        _sales_report,
        "Show the owner a sales report for a period. The report text is displayed by the app.",
    ),
    "show_cards": _Tool(
        FindProduct,
        _show_cards,
        "Show the owner their recent cards with the real state of each: recorded, rejected, open."
        " Read-only. Leave all fields empty unless the owner named a product.",
    ),
    "propose_sale": _Tool(
        ProposeQuantity,
        _propose_sale,
        "Propose recording a sale (sotildi, продал). The owner confirms it with a button.",
    ),
    "propose_restock": _Tool(
        ProposeQuantity,
        _propose_restock,
        "Propose recording goods received (keldi, kirim, привезли). Confirmed with a button.",
    ),
    "propose_price_change": _Tool(
        ProposePrice,
        _propose_price_change,
        "Propose a new price for one product variant. Confirmed with a button.",
    ),
}

TOOL_SPECS = tuple(
    ToolSpec(name, tool.description, tool.args.model_json_schema()) for name, tool in _TOOLS.items()
)


def run_tool(session: Session, turn: Turn, name: str, arguments: dict[str, Any]) -> Outcome:
    """Modelning xatosi istisno emas, natija bo'lib qaytadi: model uni tuzatishi mumkin."""
    tool = _TOOLS.get(name)
    if tool is None:
        return _error("unknown_tool", available=list(_TOOLS))
    try:
        # JSON orqali: strict rejimda ham sana matndan o'qiladi, "5" esa songa aylanmaydi.
        args = tool.args.model_validate_json(json.dumps(arguments))
    except ValidationError as error:
        problems = [
            f"{'.'.join(map(str, item['loc'])) or 'arguments'}: {item['msg']}"
            for item in error.errors()
        ]
        return _error("invalid_arguments", problems=problems)
    try:
        return tool.run(session, turn, args)
    except ShopError as error:
        return _error(type(error).__name__, message=str(error))
