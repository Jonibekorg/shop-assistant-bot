"""Biznes qoidasi buzilganda chiqadigan xatolar. Egasiga matnni chaqiruvchi tuzadi."""


class ShopError(Exception):
    """Barcha biznes xatolarining asosi."""


class ProductNotFound(ShopError):
    def __init__(self, product_id: int) -> None:
        super().__init__(f"mahsulot topilmadi: id={product_id}")
        self.product_id = product_id


class InvalidQuantity(ShopError):
    def __init__(self, quantity: int) -> None:
        super().__init__(f"soni musbat bo'lishi kerak: {quantity}")
        self.quantity = quantity


class InsufficientStock(ShopError):
    def __init__(self, requested: int, available: int) -> None:
        super().__init__(f"qoldiq yetmaydi: so'raldi {requested}, bor {available}")
        self.requested = requested
        self.available = available


class PriceChanged(ShopError):
    def __init__(self, proposed: int, current: int) -> None:
        super().__init__(f"narx o'zgargan: taklifda {proposed}, hozir {current}")
        self.proposed = proposed
        self.current = current
