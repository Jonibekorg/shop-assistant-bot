"""Narxni o'zgartirish. Commit qilmaydi, tranzaksiyani chaqiruvchi boshqaradi."""

from sqlalchemy.orm import Session

from app.db.models import Product
from app.services.errors import InvalidPrice, PriceChanged
from app.services.stock import lock_product


def change_price(session: Session, *, product_id: int, old_price: int, new_price: int) -> Product:
    """`old_price` egasi kartada ko'rgan narx, hozirgi narxga teng bo'lishi shart."""
    if new_price <= 0:
        raise InvalidPrice(new_price)

    product = lock_product(session, product_id)
    if product.price != old_price:
        raise PriceChanged(proposed=old_price, current=product.price)
    product.price = new_price
    session.flush()
    return product
