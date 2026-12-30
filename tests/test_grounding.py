import pytest

from app.agent.grounding import ambiguous_variants
from app.db.models import Product
from app.db.seed import PRODUCTS

FIELDS = ("name_uz", "name_ru", "size", "color_uz", "color_ru")
CATALOG = [Product(**dict(zip(FIELDS, row[:5], strict=True))) for row in PRODUCTS]


def variants(text, name, color, size):
    same_name = [product for product in CATALOG if product.name_uz == name]
    [chosen] = [p for p in same_name if (p.color_uz, p.size) == (color, size)]
    return {(p.color_uz, p.size) for p in ambiguous_variants(chosen, same_name, [text])}


@pytest.mark.parametrize(
    ("text", "name", "color", "size"),
    [
        ("5 ta ko'k ko'ylak M sotildi", "ko'ylak", "ko'k", "M"),
        ("5 ta kok koylak, m razmer", "ko'ylak", "ko'k", "M"),
        ("ko‘k ko‘ylak XLdan 2 ta", "ko'ylak", "ko'k", "XL"),
        ("продал 2 белые футболки, размер Л", "futbolka", "oq", "L"),
        ("2 чёрных футболки М", "futbolka", "qora", "M"),
        ("оқ футболка S 3 та сотилди", "futbolka", "oq", "S"),
        ("jinsi shim qora 32", "jinsi shim", "qora", "32"),
        # Qizil futbolka va XL ko'ylak bittadan: qolgan belgini aytish shart emas.
        ("qizil futbolka keldi, 10 ta", "futbolka", "qizil", "M"),
        ("ko'ylak XL sotildi", "ko'ylak", "ko'k", "XL"),
        ("kepka sotildi", "kepka", "qora", ""),
    ],
)
def test_said_variant_is_accepted(text, name, color, size):
    assert variants(text, name, color, size) == {(color, size)}


def test_guessed_size_is_caught():
    expected = {("ko'k", "M"), ("ko'k", "L"), ("ko'k", "XL")}
    assert variants("5 ta ko'k ko'ylak sotildi", "ko'ylak", "ko'k", "M") == expected


@pytest.mark.parametrize(
    ("text", "name", "color", "size"),
    [
        ("30 ta ko'k jinsi shim sotildi", "jinsi shim", "ko'k", "30"),
        ("30 штук синих джинсов продали", "jinsi shim", "ko'k", "30"),
        ("покупатель с деньгами, белая футболка", "futbolka", "oq", "S"),
        ("men oq futbolka sotdim", "futbolka", "oq", "M"),
        ("L ko'ylak sotildi", "ko'ylak", "ko'k", "L"),
    ],
)
def test_numbers_and_ordinary_words_are_not_attributes(text, name, color, size):
    assert len(variants(text, name, color, size)) > 1
