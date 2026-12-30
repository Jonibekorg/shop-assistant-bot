"""Qoldiqni o'zgartiradigan yagona joy: sotuv va kirim.

Funksiyalar commit qilmaydi. Tranzaksiyani chaqiruvchi boshqaradi, shunda taklif
holati va sotuv birga yoziladi yoki birga bekor bo'ladi.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import MovementReason, Product, Sale, StockMovement
from app.services.errors import InsufficientStock, InvalidQuantity, PriceChanged, ProductNotFound


def lock_product(session: Session, product_id: int) -> Product:
    """Mahsulot qatorini tranzaksiya oxirigacha qulflaydi va yangi holatini o'qiydi."""
    product = session.scalar(
        select(Product)
        .where(Product.id == product_id)
        .with_for_update()
        # Busiz sessiya oldin yuklangan eski qoldiqni qaytarishi mumkin.
        .execution_options(populate_existing=True)
    )
    if product is None:
        raise ProductNotFound(product_id)
    return product


def record_sale(
    session: Session,
    *,
    product_id: int,
    quantity: int,
    unit_price: int,
    pending_action_id: int,
) -> Sale:
    """Sotuvni yozadi. `unit_price` egasi ko'rgan narx, hozirgi narxga teng bo'lishi shart."""
    if quantity <= 0:
        raise InvalidQuantity(quantity)

    product = lock_product(session, product_id)
    if product.price != unit_price:
        raise PriceChanged(proposed=unit_price, current=product.price)
    if product.stock < quantity:
        raise InsufficientStock(requested=quantity, available=product.stock)

    sale = Sale(
        product_id=product.id,
        quantity=quantity,
        unit_price=unit_price,
        pending_action_id=pending_action_id,
    )
    session.add(sale)
    _move_stock(session, product, -quantity, MovementReason.SALE, pending_action_id)
    return sale


def record_restock(
    session: Session, *, product_id: int, quantity: int, pending_action_id: int
) -> Product:
    """Omborga kirimni yozadi va yangilangan mahsulotni qaytaradi."""
    if quantity <= 0:
        raise InvalidQuantity(quantity)

    product = lock_product(session, product_id)
    _move_stock(session, product, quantity, MovementReason.RESTOCK, pending_action_id)
    return product


def _move_stock(
    session: Session,
    product: Product,
    delta: int,
    reason: MovementReason,
    pending_action_id: int,
) -> None:
    product.stock += delta
    session.add(
        StockMovement(
            product_id=product.id,
            delta=delta,
            reason=reason,
            pending_action_id=pending_action_id,
        )
    )
    session.flush()
