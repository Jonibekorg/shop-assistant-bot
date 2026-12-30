import pytest
from sqlalchemy import func, select

from app.db.models import Product, StockMovement
from app.db.seed import PRODUCTS, seed_products
from app.services.catalog import find_products, similar_names


@pytest.fixture
def catalog(session):
    seed_products(session)
    session.commit()
    return session


def variants(products):
    return {(p.name_uz, p.color_uz, p.size) for p in products}


def test_ambiguous_request_returns_every_variant(catalog):
    found = find_products(catalog, name="ko'ylak", color="ko'k")
    assert variants(found) == {("ko'ylak", "ko'k", size) for size in ("M", "L", "XL")}


def test_size_matches_exactly(catalog):
    found = find_products(catalog, name="ko'ylak", color="ko'k", size="l")
    assert variants(found) == {("ko'ylak", "ko'k", "L")}


@pytest.mark.parametrize("name", ["ko'ylak", "koʻylak", "ko‘ylak", "ko’ylak", "  KO`YLAK "])
def test_apostrophe_and_case_variants(catalog, name):
    assert len(find_products(catalog, name=name)) == 5


def test_russian_uppercase_finds_same_products(catalog):
    russian = find_products(catalog, name="ФУТБОЛКА", color="Белый")
    assert variants(russian) == variants(find_products(catalog, name="futbolka", color="oq"))
    assert len(russian) == 3


@pytest.mark.parametrize("color", ["чёрный", "черный", "ЧЕРНЫЙ", "ЧЁРНЫЙ"])
def test_russian_yo_may_be_written_as_ye(catalog, color):
    found = variants(find_products(catalog, color=color))
    assert found
    assert found == variants(find_products(catalog, color="qora"))


def test_words_may_come_in_any_order(catalog):
    assert variants(find_products(catalog, name="shim jinsi", size="30")) == {
        ("jinsi shim", "ko'k", "30")
    }


@pytest.mark.parametrize("name", ["telefon", "%", "_"])
def test_nothing_found(catalog, name):
    assert find_products(catalog, name=name) == []


def test_seed_is_repeatable_and_keeps_changes(catalog):
    product = find_products(catalog, name="kepka")[0]
    product.price = 1
    catalog.commit()

    assert seed_products(catalog) == 0
    catalog.commit()

    catalog.refresh(product)
    assert product.price == 1
    assert catalog.scalar(select(func.count()).select_from(Product)) == len(PRODUCTS)


def test_seed_movements_match_stock(catalog):
    ledger = dict(
        catalog.execute(
            select(StockMovement.product_id, func.sum(StockMovement.delta)).group_by(
                StockMovement.product_id
            )
        ).all()
    )
    for product in catalog.scalars(select(Product)):
        assert ledger.get(product.id, 0) == product.stock


def test_cyrillic_size_letters_match(catalog):
    assert {p.size for p in find_products(catalog, name="ko'ylak", size="хл")} == {"XL"}
    assert {p.size for p in find_products(catalog, name="ko'ylak", size="М")} == {"M"}


def test_cyrillic_uzbek_is_found(catalog):
    [shirt] = find_products(catalog, name="Кўйлак", color="кўк", size="М")
    assert (shirt.name_uz, shirt.color_uz) == ("ko'ylak", "ko'k")
    assert len(find_products(catalog, name="футболка", color="оқ")) == 3
    assert len(find_products(catalog, name="жинси шим", color="қора")) == 1


@pytest.mark.parametrize(
    ("typo", "expected"),
    [
        ("kepke", "kepka"),
        ("кепкы", "кепка"),
        ("футболок", "футболка"),
        ("кепке", "kepka"),
        ("krossovka", None),
        ("кроссовки", None),
        ("paypoq", None),
        ("", None),
    ],
)
def test_similar_names(session, typo, expected):
    seed_products(session)
    found = similar_names(session, typo)
    assert (expected in found) if expected else found == []
