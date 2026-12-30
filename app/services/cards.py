"""Tasdiq kartasi va hisobot matni. Faqat bazadagi qatorlardan tuziladi, LLM matni ishlatilmaydi."""

from collections.abc import Sequence
from itertools import groupby

from app.config import SHOP_TZ
from app.db.models import ActionStatus, ActionType, PendingAction, Product
from app.services.actions import FailureReason
from app.services.reports import ReportLine, SalesReport

# Telegram xabari 4096 belgidan oshmasin.
MAX_REPORT_LINES = 30
MAX_OTHERS = 3

_TITLES = {
    ActionType.SALE: "Sotuv",
    ActionType.RESTOCK: "Kirim",
    ActionType.PRICE_CHANGE: "Narx o'zgarishi",
}


def format_money(amount: int) -> str:
    return f"{amount:,}".replace(",", " ") + " so'm"


def product_label(product: Product | ReportLine) -> str:
    return ", ".join(part for part in (product.name_uz, product.color_uz, product.size) if part)


def action_card(
    action: PendingAction, product: Product, others: Sequence[PendingAction] = ()
) -> str:
    """Taklif va uning holati. Summa taklifda saqlangan narxdan hisoblanadi.

    `others`: shu mahsulotga shu turdagi boshqa ochiq takliflar.
    """
    lines = [
        f"{_TITLES[ActionType(action.type)]}: {product_label(product)}",
        _change_line(action),
        _status_line(action, product),
    ]
    if others:
        changes = "; ".join(_change_line(other) for other in others[:MAX_OTHERS])
        lines.append(
            f"⚠️ Bu mahsulotga boshqa ochiq taklif ham bor: {changes}. "
            "Tuzatayotgan bo'lsangiz, eskisini rad eting."
        )
    return "\n".join(lines)


def report_text(report: SalesReport) -> str:
    first, last = (f"{day:%d.%m.%Y}" for day in (report.first_day, report.last_day))
    title = f"Savdo hisoboti: {first if first == last else f'{first} – {last}'}"
    if not report.lines:
        return f"{title}\nBu davrda savdo bo'lmagan."
    lines = [
        f"• {product_label(line)}: {line.quantity} dona, {format_money(line.amount)}"
        for line in report.lines[:MAX_REPORT_LINES]
    ]
    hidden = len(report.lines) - MAX_REPORT_LINES
    if hidden > 0:
        lines.append(f"… va yana {hidden} xil mahsulot")
    total = f"Jami: {report.quantity} dona, {format_money(report.amount)}"
    return "\n".join([title, *lines, total])


def stock_text(products: Sequence[Product]) -> str:
    """Qoldiq va narxlar: nomi, rangi va narxi bir xil variantlar bitta qatorda.

    Mahsulotlar nom va rang bo'yicha tartiblangan bo'lishi kerak.
    """
    if not products:
        return "Ombor qoldig'i\nMahsulot yo'q."
    groups = [
        list(group)
        for _, group in groupby(products, key=lambda p: (p.name_uz, p.color_uz, p.price))
    ]
    lines = [_stock_line(group) for group in groups[:MAX_REPORT_LINES]]
    hidden = len(groups) - MAX_REPORT_LINES
    if hidden > 0:
        lines.append(f"… va yana {hidden} xil mahsulot, nomini yozib so'rang")
    total = f"Jami: {sum(product.stock for product in products)} dona"
    return "\n".join(["Ombor qoldig'i", *lines, total])


def _stock_line(group: Sequence[Product]) -> str:
    title = f"• {group[0].name_uz}, {group[0].color_uz}"
    sizes = ", ".join(
        f"{product.size} – {product.stock}" if product.size else str(product.stock)
        for product in group
    )
    return f"{title}: {sizes} dona, {format_money(group[0].price)}"


def _change_line(action: PendingAction) -> str:
    match action.type:
        case ActionType.SALE:
            total = format_money(action.quantity * action.unit_price)
            return f"{action.quantity} dona × {format_money(action.unit_price)} = {total}"
        case ActionType.RESTOCK:
            return f"+{action.quantity} dona"
        case _:
            return f"{format_money(action.unit_price)} → {format_money(action.new_price)}"


def _status_line(action: PendingAction, product: Product) -> str:
    match action.status:
        case ActionStatus.PENDING:
            deadline = action.expires_at.astimezone(SHOP_TZ)
            return f"Hozirgi qoldiq: {product.stock} dona. Tasdiqlash muddati: {deadline:%H:%M}"
        case ActionStatus.CONFIRMED:
            return "✅ Tasdiqlandi va yozildi"
        case ActionStatus.REJECTED:
            return "❌ Rad etildi, hech narsa yozilmadi"
        case ActionStatus.EXPIRED:
            return "⌛ Muddati o'tgan, hech narsa yozilmadi"
        case _:
            return f"⚠️ Yozilmadi: {_failure_text(action, product)}"


def _failure_text(action: PendingAction, product: Product) -> str:
    match action.failure_reason:
        case FailureReason.INSUFFICIENT_STOCK:
            return f"qoldiq yetmadi (hozir {product.stock} dona)"
        case FailureReason.PRICE_CHANGED:
            return f"narx o'zgargan (hozir {format_money(product.price)})"
        case _:
            return "noma'lum sabab"
