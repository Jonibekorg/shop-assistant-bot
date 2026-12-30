from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import ActionType, MovementReason, Product, Sale, StockMovement
from app.services.errors import InsufficientStock, InvalidQuantity, PriceChanged, ProductNotFound
from app.services.stock import record_restock, record_sale


def ledger_sum(session, product_id):
    return session.scalar(
        select(func.sum(StockMovement.delta)).where(StockMovement.product_id == product_id)
    )


def count(session, model):
    return session.scalar(select(func.count()).select_from(model))


def test_sale_writes_sale_movement_and_stock(session, make_product, make_action):
    product = make_product(stock=10, price=150_000)
    action_id = make_action(product, quantity=4)

    record_sale(
        session, product_id=product.id, quantity=4, unit_price=150_000, pending_action_id=action_id
    )
    session.commit()

    sale = session.scalars(select(Sale)).one()
    assert (sale.quantity, sale.unit_price, sale.pending_action_id) == (4, 150_000, action_id)
    movement = session.scalars(select(StockMovement).where(StockMovement.delta < 0)).one()
    assert (movement.delta, movement.reason) == (-4, MovementReason.SALE)
    session.refresh(product)
    assert product.stock == 6 == ledger_sum(session, product.id)


def test_whole_stock_can_be_sold(session, make_product, make_action):
    product = make_product(stock=3)
    record_sale(
        session,
        product_id=product.id,
        quantity=3,
        unit_price=product.price,
        pending_action_id=make_action(product),
    )
    assert product.stock == 0


def test_restock_adds_stock_without_sale(session, make_product, make_action):
    product = make_product(stock=0)
    action_id = make_action(product, ActionType.RESTOCK, 7)

    record_restock(session, product_id=product.id, quantity=7, pending_action_id=action_id)
    session.commit()

    session.refresh(product)
    assert product.stock == 7 == ledger_sum(session, product.id)
    assert count(session, Sale) == 0


@pytest.mark.parametrize(
    ("quantity", "unit_price", "error"),
    [
        (11, 150_000, InsufficientStock),
        (1, 140_000, PriceChanged),
        (0, 150_000, InvalidQuantity),
        (-2, 150_000, InvalidQuantity),
    ],
)
def test_refused_sale_writes_nothing(
    session, make_product, make_action, quantity, unit_price, error
):
    product = make_product(stock=10, price=150_000)
    action_id = make_action(product)

    with pytest.raises(error):
        record_sale(
            session,
            product_id=product.id,
            quantity=quantity,
            unit_price=unit_price,
            pending_action_id=action_id,
        )
    # Rollback emas, commit: servisning o'zi yarim yozuv qoldirmasligini tekshiradi.
    session.commit()

    session.refresh(product)
    assert product.stock == 10
    assert count(session, Sale) == 0
    assert count(session, StockMovement) == 1


@pytest.mark.parametrize("quantity", [0, -5])
def test_restock_needs_positive_quantity(session, make_product, make_action, quantity):
    product = make_product()
    with pytest.raises(InvalidQuantity):
        record_restock(
            session,
            product_id=product.id,
            quantity=quantity,
            pending_action_id=make_action(product, ActionType.RESTOCK),
        )


def test_unknown_product(session):
    with pytest.raises(ProductNotFound):
        record_restock(session, product_id=999, quantity=1, pending_action_id=1)


def test_same_action_cannot_be_sold_twice(session, make_product, make_action):
    product = make_product(stock=10)
    sale = dict(
        product_id=product.id,
        quantity=1,
        unit_price=product.price,
        pending_action_id=make_action(product),
    )
    record_sale(session, **sale)
    session.commit()

    with pytest.raises(IntegrityError, match="uq_sales_pending_action_id"):
        record_sale(session, **sale)
    session.rollback()
    assert product.stock == 9


def test_same_action_cannot_be_restocked_twice(session, make_product, make_action):
    product = make_product(stock=10)
    restock = dict(
        product_id=product.id,
        quantity=5,
        pending_action_id=make_action(product, ActionType.RESTOCK, 5),
    )
    record_restock(session, **restock)
    session.commit()

    with pytest.raises(IntegrityError, match="uq_stock_movements_pending_action_id"):
        record_restock(session, **restock)
    session.rollback()
    assert product.stock == 15


def test_stale_product_in_session_is_reread(clean_engine, session, make_product, make_action):
    product = make_product(stock=10)
    action_id = make_action(product)
    assert product.stock == 10  # sessiya endi eski qiymatni xotirada saqlaydi

    with clean_engine.begin() as other:
        other.execute(update(Product).values(stock=2))

    with pytest.raises(InsufficientStock) as caught:
        record_sale(
            session,
            product_id=product.id,
            quantity=5,
            unit_price=product.price,
            pending_action_id=action_id,
        )
    assert caught.value.available == 2


def test_parallel_sales_cannot_oversell(clean_engine, session, make_product, make_action):
    """Qoldiq 5, ikki tranzaksiya bir paytda 3 tadan sotadi: faqat bittasi o'tadi."""
    product = make_product(stock=5)
    product_id, price = product.id, product.price
    action_ids = [make_action(product, quantity=3) for _ in range(2)]
    session.commit()
    barrier = Barrier(2, timeout=10)

    def sell(action_id):
        with Session(clean_engine) as own_session:
            # Ikkalasi ham qulfdan oldin eski qoldiqni ko'radi.
            assert own_session.get(Product, product_id).stock == 5
            barrier.wait()
            try:
                record_sale(
                    own_session,
                    product_id=product_id,
                    quantity=3,
                    unit_price=price,
                    pending_action_id=action_id,
                )
                own_session.commit()
                return "sold"
            except InsufficientStock as error:
                return error.available

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(sell, action_ids))

    assert sorted(results, key=str) == [2, "sold"]
    session.refresh(product)
    assert product.stock == 2 == ledger_sum(session, product_id)
    assert count(session, Sale) == 1


@pytest.mark.parametrize(
    ("statement", "constraint"),
    [
        ("UPDATE products SET stock = -1", "ck_products_stock_not_negative"),
        ("UPDATE products SET price = -1", "ck_products_price_not_negative"),
        (
            "INSERT INTO stock_movements (product_id, delta, reason)"
            " SELECT id, -1, 'sale' FROM products",
            "ck_stock_movements_delta_matches_reason",
        ),
        (
            "INSERT INTO products (name_uz, name_ru, size, color_uz, color_ru, price)"
            " SELECT name_uz, name_ru, size, color_uz, color_ru, 1 FROM products",
            "uq_products_name_uz_size_color_uz",
        ),
        (
            "INSERT INTO pending_actions (telegram_id, type, product_id, quantity, expires_at)"
            " SELECT 1, 'sale', id, 1, now() FROM products",
            "ck_pending_actions_fields_match_type",
        ),
    ],
)
def test_database_refuses_bad_rows_without_services(session, make_product, statement, constraint):
    make_product()
    with pytest.raises(IntegrityError, match=constraint):
        session.execute(text(statement))
