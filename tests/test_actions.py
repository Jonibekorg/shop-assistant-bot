from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import ActionStatus, PendingAction, Product, Sale, StockMovement
from app.services import actions
from app.services.actions import (
    MAX_PRICE,
    MAX_QUANTITY,
    FailureReason,
    confirm_action,
    propose_price_change,
    propose_restock,
    propose_sale,
    reject_action,
)
from app.services.errors import (
    ActionNotFound,
    InsufficientStock,
    InvalidPrice,
    InvalidQuantity,
    ProductNotFound,
    SamePrice,
)

OWNER = 1


def count(session, model):
    return session.scalar(select(func.count()).select_from(model))


@pytest.fixture
def run(clean_engine):
    """Har bir amal alohida sessiya va commit bilan, xuddi alohida so'rovdek."""

    def run(function, **arguments):
        with Session(clean_engine, expire_on_commit=False) as own_session:
            action = function(own_session, telegram_id=OWNER, **arguments)
            own_session.commit()
            return action

    return run


@pytest.fixture
def stored(clean_engine):
    """Bazaga haqiqatan yozilgan holatni yangi sessiyada o'qiydi."""

    def stored(model, id):
        with Session(clean_engine) as own_session:
            return own_session.get(model, id)

    return stored


@pytest.fixture
def expire(session):
    def expire(action_id):
        row = session.get(PendingAction, action_id)
        row.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        session.commit()

    return expire


def test_proposal_changes_nothing_but_pending_actions(session, make_product, run, stored):
    product = make_product(stock=10, price=150_000)
    before = datetime.now(UTC)

    sale = run(propose_sale, product_id=product.id, quantity=4)
    run(propose_restock, product_id=product.id, quantity=4)
    run(propose_price_change, product_id=product.id, new_price=1)

    assert (sale.status, sale.quantity, sale.unit_price) == (ActionStatus.PENDING, 4, 150_000)
    assert sale.expires_at >= before + actions.ACTION_TTL
    assert (stored(Product, product.id).stock, stored(Product, product.id).price) == (10, 150_000)
    assert count(session, Sale) == 0
    assert count(session, StockMovement) == 1


def test_confirmed_sale_restock_and_price_change(session, make_product, run, stored):
    product = make_product(stock=10, price=150_000)

    for function, fields in [
        (propose_sale, {"quantity": 4}),
        (propose_restock, {"quantity": 7}),
        (propose_price_change, {"new_price": 170_000}),
    ]:
        action = run(function, product_id=product.id, **fields)
        assert run(confirm_action, action_id=action.id).status == ActionStatus.CONFIRMED
        assert stored(PendingAction, action.id).status == ActionStatus.CONFIRMED

    saved = stored(Product, product.id)
    assert (saved.stock, saved.price) == (13, 170_000)
    sale = session.scalars(select(Sale)).one()
    assert (sale.quantity, sale.unit_price) == (4, 150_000)


@pytest.mark.parametrize("quantity", [0, -1, MAX_QUANTITY + 1])
def test_bad_quantity_is_not_proposed(session, make_product, quantity):
    product = make_product()
    for propose in (propose_sale, propose_restock):
        with pytest.raises(InvalidQuantity):
            propose(session, telegram_id=OWNER, product_id=product.id, quantity=quantity)
    assert count(session, PendingAction) == 0


@pytest.mark.parametrize(
    ("new_price", "error"),
    [(0, InvalidPrice), (-1, InvalidPrice), (MAX_PRICE + 1, InvalidPrice), (150_000, SamePrice)],
)
def test_bad_price_is_not_proposed(session, make_product, new_price, error):
    product = make_product(price=150_000)
    with pytest.raises(error):
        propose_price_change(session, telegram_id=OWNER, product_id=product.id, new_price=new_price)


def test_impossible_sale_is_not_proposed(session, make_product):
    product = make_product(stock=3)
    with pytest.raises(InsufficientStock):
        propose_sale(session, telegram_id=OWNER, product_id=product.id, quantity=4)
    with pytest.raises(ProductNotFound):
        propose_sale(session, telegram_id=OWNER, product_id=999, quantity=1)


def test_second_confirm_returns_same_result(session, make_product, run, stored):
    product = make_product(stock=10)
    action = run(propose_sale, product_id=product.id, quantity=4)

    results = [run(confirm_action, action_id=action.id).status for _ in range(2)]

    assert results == [ActionStatus.CONFIRMED] * 2
    assert stored(Product, product.id).stock == 6
    assert count(session, Sale) == 1


def test_old_price_change_cannot_be_replayed(make_product, run, stored):
    """Narx o'zgarishida UNIQUE himoyasi yo'q: takrorni faqat taklif holati to'xtatadi."""
    product = make_product(price=100)
    first = run(propose_price_change, product_id=product.id, new_price=200)
    run(confirm_action, action_id=first.id)
    for price in (300, 100):
        action = run(propose_price_change, product_id=product.id, new_price=price)
        run(confirm_action, action_id=action.id)

    # Narx yana 100: taklifdagi eski narx mos keladi, lekin taklif allaqachon ishlatilgan.
    assert run(confirm_action, action_id=first.id).status == ActionStatus.CONFIRMED
    assert stored(Product, product.id).price == 100


def test_finished_action_does_not_change(make_product, run, stored, expire):
    product = make_product(stock=10)
    confirmed = run(propose_sale, product_id=product.id, quantity=1)
    run(confirm_action, action_id=confirmed.id)
    rejected = run(propose_sale, product_id=product.id, quantity=1)
    assert run(reject_action, action_id=rejected.id).status == ActionStatus.REJECTED

    # Muddati o'tgach ham yakuniy holat `expired` ga aylanmaydi.
    expire(confirmed.id)
    assert run(reject_action, action_id=confirmed.id).status == ActionStatus.CONFIRMED
    assert run(confirm_action, action_id=rejected.id).status == ActionStatus.REJECTED
    assert stored(Product, product.id).stock == 9


@pytest.mark.parametrize("press", [confirm_action, reject_action])
def test_expired_action_is_not_applied(session, make_product, run, stored, expire, press):
    product = make_product(stock=10)
    action = run(propose_sale, product_id=product.id, quantity=1)
    expire(action.id)

    assert run(press, action_id=action.id).status == ActionStatus.EXPIRED
    assert stored(PendingAction, action.id).status == ActionStatus.EXPIRED
    assert stored(Product, product.id).stock == 10
    assert count(session, Sale) == 0


def test_stock_is_checked_again_at_confirm(session, make_product, run, stored):
    product = make_product(stock=5)
    first, second = (run(propose_sale, product_id=product.id, quantity=3) for _ in range(2))
    run(confirm_action, action_id=first.id)
    run(confirm_action, action_id=second.id)

    saved = stored(PendingAction, second.id)
    assert (saved.status, saved.failure_reason) == (
        ActionStatus.FAILED,
        FailureReason.INSUFFICIENT_STOCK,
    )
    assert stored(Product, product.id).stock == 2

    # Tovar kelsa ham, muvaffaqiyatsiz taklif qayta tirilmaydi.
    restock = run(propose_restock, product_id=product.id, quantity=10)
    run(confirm_action, action_id=restock.id)
    assert run(confirm_action, action_id=second.id).status == ActionStatus.FAILED
    assert count(session, Sale) == 1


def test_price_change_after_proposal_stops_old_proposals(session, make_product, run, stored):
    product = make_product(price=100)
    sale = run(propose_sale, product_id=product.id, quantity=1)
    other_price = run(propose_price_change, product_id=product.id, new_price=300)
    price = run(propose_price_change, product_id=product.id, new_price=200)
    run(confirm_action, action_id=price.id)

    for action in (sale, other_price):
        run(confirm_action, action_id=action.id)
        saved = stored(PendingAction, action.id)
        assert (saved.status, saved.failure_reason) == (
            ActionStatus.FAILED,
            FailureReason.PRICE_CHANGED,
        )
    assert stored(Product, product.id).price == 200
    assert count(session, Sale) == 0


@pytest.mark.parametrize("press", [confirm_action, reject_action])
def test_only_the_proposer_can_decide(session, make_product, run, stored, press):
    product = make_product()
    action = run(propose_sale, product_id=product.id, quantity=1)
    with pytest.raises(ActionNotFound):
        press(session, telegram_id=OWNER + 1, action_id=action.id)
    assert stored(PendingAction, action.id).status == ActionStatus.PENDING


def press_together(engine, *presses):
    """Ikkala tranzaksiya taklifni `pending` holatida ko'rib, keyin bir paytda bosadi."""
    barrier = Barrier(len(presses), timeout=10)

    def press(item):
        function, action_id = item
        with Session(engine) as own_session:
            # O'zgaruvchida saqlanadi: aks holda sessiya eski nusxani unutib, test kuchsizlanadi.
            stale = own_session.get(PendingAction, action_id)
            assert stale.status == ActionStatus.PENDING
            barrier.wait()
            status = function(own_session, telegram_id=OWNER, action_id=action_id).status
            own_session.commit()
            return status

    with ThreadPoolExecutor(len(presses)) as pool:
        return list(pool.map(press, presses))


@pytest.mark.parametrize(
    ("propose", "fields", "expected"),
    [
        (propose_sale, {"quantity": 4}, (6, 150_000)),
        (propose_restock, {"quantity": 4}, (14, 150_000)),
        (propose_price_change, {"new_price": 200_000}, (10, 200_000)),
    ],
)
def test_parallel_double_confirm(
    clean_engine, make_product, run, stored, propose, fields, expected
):
    product = make_product(stock=10, price=150_000)
    action = run(propose, product_id=product.id, **fields)

    press = (confirm_action, action.id)
    assert press_together(clean_engine, press, press) == [ActionStatus.CONFIRMED] * 2

    saved = stored(Product, product.id)
    assert (saved.stock, saved.price) == expected


def test_parallel_confirm_and_reject_agree(clean_engine, session, make_product, run, stored):
    product = make_product(stock=10)
    action = run(propose_sale, product_id=product.id, quantity=1)

    results = press_together(clean_engine, (confirm_action, action.id), (reject_action, action.id))

    # Kim birinchi ulgursa, ikkalasi ham o'sha natijani ko'radi va baza unga mos.
    assert len(set(results)) == 1
    sold = results[0] == ActionStatus.CONFIRMED
    assert count(session, Sale) == int(sold)
    assert stored(Product, product.id).stock == (9 if sold else 10)
