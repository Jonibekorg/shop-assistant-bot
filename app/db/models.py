"""Jadval modellari. Pul butun so'mda (BIGINT), vaqt timestamptz."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class ActionType(StrEnum):
    SALE = "sale"
    RESTOCK = "restock"
    PRICE_CHANGE = "price_change"


class ActionStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    EXPIRED = "expired"
    FAILED = "failed"


class MovementReason(StrEnum):
    INITIAL = "initial"
    SALE = "sale"
    RESTOCK = "restock"


def _one_of(column: str, values: type[StrEnum]) -> str:
    return f"{column} IN ({', '.join(f"'{value}'" for value in values)})"


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {str: Text, datetime: DateTime(timezone=True)}


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("name_uz", "size", "color_uz"),
        CheckConstraint("price >= 0", name="price_not_negative"),
        CheckConstraint("stock >= 0", name="stock_not_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name_uz: Mapped[str]
    name_ru: Mapped[str]
    # O'lchami yo'q mahsulotda bo'sh matn: NULL bo'lsa, UNIQUE takrorni ushlamaydi.
    size: Mapped[str] = mapped_column(server_default="")
    color_uz: Mapped[str]
    color_ru: Mapped[str]
    price: Mapped[int] = mapped_column(BigInteger)
    stock: Mapped[int] = mapped_column(server_default="0")


class PendingAction(Base):
    __tablename__ = "pending_actions"
    __table_args__ = (
        CheckConstraint(_one_of("type", ActionType), name="type_valid"),
        CheckConstraint(_one_of("status", ActionStatus), name="status_valid"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_price >= 0", name="unit_price_not_negative"),
        CheckConstraint("new_price >= 0", name="new_price_not_negative"),
        # Har bir amal turi o'ziga kerakli maydonlar bilan keladi.
        CheckConstraint(
            "(type = 'sale' AND quantity IS NOT NULL AND unit_price IS NOT NULL)"
            " OR (type = 'restock' AND quantity IS NOT NULL)"
            " OR (type = 'price_change' AND new_price IS NOT NULL)",
            name="fields_match_type",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger)
    type: Mapped[str]
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int | None]
    unit_price: Mapped[int | None] = mapped_column(BigInteger)
    new_price: Mapped[int | None] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(server_default=ActionStatus.PENDING.value)
    failure_reason: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    expires_at: Mapped[datetime]


class Sale(Base):
    __tablename__ = "sales"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_price >= 0", name="unit_price_not_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int]
    unit_price: Mapped[int] = mapped_column(BigInteger)
    sold_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
    # UNIQUE: bitta taklifdan ikkita sotuv yozib bo'lmaydi.
    pending_action_id: Mapped[int] = mapped_column(ForeignKey("pending_actions.id"), unique=True)


class StockMovement(Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        # Ishora sababga mos; boshlang'ich qoldiqdan boshqa hammasi taklifga bog'langan.
        CheckConstraint(
            "(reason = 'initial' AND delta > 0 AND pending_action_id IS NULL)"
            " OR (reason = 'sale' AND delta < 0 AND pending_action_id IS NOT NULL)"
            " OR (reason = 'restock' AND delta > 0 AND pending_action_id IS NOT NULL)",
            name="delta_matches_reason",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    delta: Mapped[int]
    reason: Mapped[str]
    # UNIQUE: kirim ham bitta taklifdan bir marta yoziladi (sales'da bunday qator yo'q).
    pending_action_id: Mapped[int | None] = mapped_column(
        ForeignKey("pending_actions.id"), unique=True
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant')", name="role_valid"),
        Index(None, "telegram_id", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger)
    role: Mapped[str]
    content: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class RequestLog(Base):
    __tablename__ = "request_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger)
    request_text: Mapped[str]
    tool_name: Mapped[str | None]
    arguments: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    duration_ms: Mapped[int | None]
    input_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    error: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
