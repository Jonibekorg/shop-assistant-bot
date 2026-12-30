"""Mahsulot qidirish. Bir nechta mos kelsa, hammasi qaytadi: tanlash egasining ishi."""

from collections.abc import Sequence

from sqlalchemy import ColumnElement, Text, func, or_, select
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.db.models import Product

# O'zbekcha o', g' harflari va tutuq belgisi turli belgilar bilan yoziladi.
_APOSTROPHES = str.maketrans(dict.fromkeys("ʻʼ‘’`´", "'"))


# Kirillcha "М", "ХЛ" ko'rinishi lotinchadan farq qilmaydi yoki uning tarjimasi.
_SIZE_LETTERS = str.maketrans("МХСЛ", "MXSL")


_CYRILLIC = dict(zip("абвгдежзийклмнопрстуфхцэқҳъь", "abvgdejziyklmnoprstufxseqh''", strict=True))
_CYRILLIC |= {"ё": "yo", "ч": "ch", "ш": "sh", "ю": "yu", "я": "ya", "ў": "o'", "ғ": "g'"}
_TO_LATIN = str.maketrans(_CYRILLIC)


def to_latin(value: str) -> str:
    """Kirillcha o'zbekchani lotinchaga o'giradi: "кўк" → "ko'k"."""
    return value.lower().translate(_TO_LATIN)


def normalize_size(value: str) -> str:
    return normalize_text(value).upper().translate(_SIZE_LETTERS)


def normalize_text(value: str) -> str:
    """Apostroflarni bitta ko'rinishga keltiradi va ortiqcha bo'shliqlarni olib tashlaydi."""
    return " ".join(value.translate(_APOSTROPHES).split())


def _contains(column: InstrumentedAttribute[str], value: str) -> ColumnElement[bool]:
    """Katta-kichik harf va "ё"/"е" farqisiz qisman moslik ("черный" "чёрный" ni topadi)."""
    folded = func.replace(func.lower(column), "ё", "е", type_=Text)
    return folded.contains(value.lower().replace("ё", "е"), autoescape=True)


def find_products(
    session: Session, *, name: str = "", color: str = "", size: str = ""
) -> Sequence[Product]:
    """Berilgan belgilarning hammasiga mos mahsulotlar. Bo'sh belgi hisobga olinmaydi.

    Nom va rang ikkala tilda, qisman moslik bilan qidiriladi. O'lcham aniq mos kelishi
    kerak, aks holda "L" so'rovi "XL" ni ham topadi.
    """
    query = select(Product).order_by(Product.name_uz, Product.color_uz, Product.id)
    for word in normalize_text(name).split():
        query = query.where(
            or_(
                _contains(Product.name_uz, word),
                _contains(Product.name_uz, to_latin(word)),
                _contains(Product.name_ru, word),
            )
        )
    if color := normalize_text(color):
        query = query.where(
            or_(
                _contains(Product.color_uz, color),
                _contains(Product.color_uz, to_latin(color)),
                _contains(Product.color_ru, color),
            )
        )
    if size := normalize_size(size):
        query = query.where(func.upper(Product.size) == size)
    return session.scalars(query).all()
