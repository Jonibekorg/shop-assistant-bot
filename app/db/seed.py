"""O'ylab topilgan namuna mahsulotlar.

Ishga tushirish: python -m app.db.seed
Qayta ishga tushirsa, mavjud mahsulotning narxi va qoldig'iga tegmaydi.
"""

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import MovementReason, Product, StockMovement
from app.db.session import get_session_factory

# name_uz, name_ru, size, color_uz, color_ru, price, stock
PRODUCTS = [
    # Ataylab o'xshash variantlar: "ko'k ko'ylak" deyilsa, bot o'lchamni so'rashi kerak.
    ("ko'ylak", "рубашка", "M", "ko'k", "синий", 150_000, 12),
    ("ko'ylak", "рубашка", "L", "ko'k", "синий", 150_000, 8),
    ("ko'ylak", "рубашка", "XL", "ko'k", "синий", 160_000, 3),
    ("ko'ylak", "рубашка", "M", "oq", "белый", 145_000, 10),
    ("ko'ylak", "рубашка", "L", "oq", "белый", 145_000, 6),
    ("futbolka", "футболка", "S", "oq", "белый", 70_000, 20),
    ("futbolka", "футболка", "M", "oq", "белый", 70_000, 25),
    ("futbolka", "футболка", "L", "oq", "белый", 70_000, 15),
    ("futbolka", "футболка", "M", "qora", "чёрный", 75_000, 18),
    ("futbolka", "футболка", "L", "qora", "чёрный", 75_000, 1),
    ("futbolka", "футболка", "M", "qizil", "красный", 75_000, 0),
    ("jinsi shim", "джинсы", "30", "ko'k", "синий", 240_000, 7),
    ("jinsi shim", "джинсы", "32", "ko'k", "синий", 240_000, 9),
    ("jinsi shim", "джинсы", "32", "qora", "чёрный", 250_000, 5),
    ("klassik shim", "брюки", "48", "qora", "чёрный", 220_000, 4),
    ("klassik shim", "брюки", "50", "kulrang", "серый", 220_000, 4),
    ("kurtka", "куртка", "L", "qora", "чёрный", 480_000, 3),
    ("kurtka", "куртка", "XL", "yashil", "зелёный", 495_000, 2),
    ("sviter", "свитер", "M", "kulrang", "серый", 190_000, 8),
    ("sviter", "свитер", "L", "jigarrang", "коричневый", 190_000, 5),
    ("yubka", "юбка", "S", "qora", "чёрный", 130_000, 6),
    ("kepka", "кепка", "", "qora", "чёрный", 55_000, 14),
    ("sharf", "шарф", "", "qizil", "красный", 60_000, 9),
    ("kamar", "ремень", "", "jigarrang", "коричневый", 85_000, 11),
]


def seed_products(session: Session) -> int:
    """Yo'q mahsulotlarni qo'shadi va nechta qo'shilganini qaytaradi. Commit qilmaydi."""
    added = 0
    for name_uz, name_ru, size, color_uz, color_ru, price, stock in PRODUCTS:
        product_id = session.scalar(
            insert(Product)
            .values(
                name_uz=name_uz,
                name_ru=name_ru,
                size=size,
                color_uz=color_uz,
                color_ru=color_ru,
                price=price,
                stock=stock,
            )
            .on_conflict_do_nothing(index_elements=["name_uz", "size", "color_uz"])
            .returning(Product.id)
        )
        if product_id is None:
            continue
        added += 1
        if stock:
            session.add(
                StockMovement(product_id=product_id, delta=stock, reason=MovementReason.INITIAL)
            )
    session.flush()
    return added


def main() -> None:
    with get_session_factory().begin() as session:
        added = seed_products(session)
    print(f"Qo'shildi: {added} ta, ro'yxatda: {len(PRODUCTS)} ta")


if __name__ == "__main__":
    main()
