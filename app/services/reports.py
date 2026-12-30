"""Savdo hisoboti. Kunlar do'kon vaqti (Asia/Tashkent) bo'yicha hisoblanadi."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import SHOP_TZ
from app.db.models import Product, Sale


@dataclass(frozen=True)
class ReportLine:
    product_id: int
    name_uz: str
    name_ru: str
    size: str
    color_uz: str
    color_ru: str
    quantity: int
    amount: int


@dataclass(frozen=True)
class SalesReport:
    first_day: date
    last_day: date
    lines: tuple[ReportLine, ...]

    @property
    def quantity(self) -> int:
        return sum(line.quantity for line in self.lines)

    @property
    def amount(self) -> int:
        return sum(line.amount for line in self.lines)


def shop_today() -> date:
    return datetime.now(SHOP_TZ).date()


def sales_report(session: Session, first_day: date, last_day: date) -> SalesReport:
    """Ikkala kunni ham o'z ichiga olgan davr hisoboti, tushumi kattasidan boshlab."""
    if first_day > last_day:
        raise ValueError("davr boshi oxiridan keyin bo'lishi mumkin emas")

    # Yarim ochiq oraliq: oxirgi kunning so'nggi soniyasi ham, ertangi 00:00 ham to'g'ri tushadi.
    start = datetime.combine(first_day, time.min, SHOP_TZ)
    end = datetime.combine(last_day + timedelta(days=1), time.min, SHOP_TZ)
    quantity = func.sum(Sale.quantity)
    amount = func.sum(Sale.quantity * Sale.unit_price)
    rows = session.execute(
        select(Product, quantity, amount)
        .join(Sale, Sale.product_id == Product.id)
        .where(Sale.sold_at >= start, Sale.sold_at < end)
        .group_by(Product.id)
        .order_by(amount.desc(), Product.id)
    )
    lines = tuple(
        ReportLine(
            product_id=product.id,
            name_uz=product.name_uz,
            name_ru=product.name_ru,
            size=product.size,
            color_uz=product.color_uz,
            color_ru=product.color_ru,
            quantity=int(total_quantity),
            # SUM(BIGINT) Decimal qaytaradi, pul esa butun son.
            amount=int(total_amount),
        )
        for product, total_quantity, total_amount in rows
    )
    return SalesReport(first_day, last_day, lines)
