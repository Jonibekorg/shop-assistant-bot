"""Model tanlagan variantni egasi haqiqatan aytganmi, shuni tekshiradi.

Egasi "ko'k ko'ylak" desa, model o'zidan "M" qo'shib yuborishi mumkin. Shunda qidiruv
bitta mahsulot topadi va taxmin sezilmay qoladi. Shuning uchun egasi yozmagan
o'lcham yoki rang hisobga olinmaydi. Shubhali holatda natija ortiqcha savol bo'ladi,
noto'g'ri taklif emas.
"""

import re
from collections.abc import Sequence

from app.db.models import Product
from app.services.catalog import normalize_size, normalize_text, to_latin

# "30 ta shim" dagi 30 soni, o'lcham emas.
_COUNT = re.compile(r"\d+\s*(?:ta|dona|шт|штук\w*|та|дона)\b", re.IGNORECASE)
_SIZE_SUFFIX = r"(?:dan|li|lik|ni|ga|si|i)?"


def ambiguous_variants(
    product: Product, same_name: Sequence[Product], owner_words: Sequence[str]
) -> list[Product]:
    """Egasi aytgan belgilarga mos variantlar. Bittadan ko'p bo'lsa, so'rash kerak."""
    text = normalize_text(" ".join(owner_words))
    size_said = _mentions_size(text, product.size)
    color_said = _mentions_color(text, product)
    return [
        other
        for other in same_name
        if (not size_said or other.size == product.size)
        and (not color_said or other.color_uz == product.color_uz)
    ]


def _mentions_size(text: str, size: str) -> bool:
    if not size:
        return False
    # Kichik "с" o'lcham emas, ruscha predlog.
    text = re.sub(r"\bс\b", " ", _COUNT.sub(" ", text)).replace("'", "")
    pattern = rf"\b{re.escape(size)}{_SIZE_SUFFIX}\b"
    return re.search(pattern, normalize_size(text), re.IGNORECASE) is not None


def _mentions_color(text: str, product: Product) -> bool:
    text = text.lower().replace("ё", "е").replace("'", "")
    words = re.findall(r"\w+", text)
    uzbek = product.color_uz.lower().replace("'", "")
    # Ruscha sifatning oxirgi ikki harfi kelishik bilan o'zgaradi: "белый", "белых".
    russian = product.color_ru.lower().replace("ё", "е")[:-2]
    return any(
        word.startswith((uzbek, russian)) or to_latin(word).replace("'", "").startswith(uzbek)
        for word in words
    )
