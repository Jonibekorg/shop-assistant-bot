from datetime import date, datetime

import pytest

from app.config import SHOP_TZ
from app.db.models import Sale
from app.services.reports import sales_report

DAY = date(2026, 12, 15)


@pytest.fixture
def sell_at(session, make_action):
    def sell(product, quantity, unit_price, *moment):
        session.add(
            Sale(
                product_id=product.id,
                quantity=quantity,
                unit_price=unit_price,
                sold_at=datetime(*moment, tzinfo=SHOP_TZ),
                pending_action_id=make_action(product),
            )
        )
        session.commit()

    return sell


def test_day_starts_at_tashkent_midnight(session, make_product, sell_at):
    product = make_product()
    sell_at(product, 1, 100, 2026, 12, 14, 23, 59, 59)
    sell_at(product, 2, 100, 2026, 12, 15, 0, 0, 0)  # UTC bo'yicha hali 14-dekabr
    sell_at(product, 4, 100, 2026, 12, 15, 23, 59, 59)
    sell_at(product, 8, 100, 2026, 12, 16, 0, 0, 0)

    assert sales_report(session, DAY, DAY).quantity == 6
    assert sales_report(session, date(2026, 12, 14), date(2026, 12, 16)).quantity == 15


def test_amount_uses_price_at_sale_time(session, make_product, sell_at):
    shirt = make_product(price=999)
    belt = make_product(name_uz="kamar", name_ru="ремень", size="")
    sell_at(shirt, 2, 150_000, 2026, 12, 15, 10)
    sell_at(shirt, 1, 160_000, 2026, 12, 15, 11)
    sell_at(belt, 1, 3_000_000_000, 2026, 12, 15, 12)  # 32 bitdan katta summa

    report = sales_report(session, DAY, DAY)

    assert [(line.product_id, line.quantity, line.amount) for line in report.lines] == [
        (belt.id, 1, 3_000_000_000),
        (shirt.id, 3, 460_000),
    ]
    assert report.amount == 3_000_460_000
    assert type(report.lines[0].amount) is int


def test_empty_period(session):
    report = sales_report(session, DAY, DAY)
    assert (report.lines, report.quantity, report.amount) == ((), 0, 0)


def test_reversed_period_is_refused(session):
    with pytest.raises(ValueError):
        sales_report(session, date(2026, 12, 16), DAY)
