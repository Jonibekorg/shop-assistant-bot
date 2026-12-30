from datetime import UTC, datetime

import pytest

from app.db.models import PendingAction, Product
from app.services.cards import action_card


def card(product=None, **action):
    product = {
        "name_uz": "ko'ylak",
        "color_uz": "ko'k",
        "size": "M",
        "price": 170_000,
        "stock": 10,
    } | (product or {})
    action = {
        "type": "sale",
        "status": "pending",
        "quantity": 5,
        "unit_price": 150_000,
        "expires_at": datetime(2026, 12, 15, 19, 30, tzinfo=UTC),
    } | action
    return action_card(PendingAction(**action), Product(**product)).split("\n")


def test_sale_total_uses_proposed_price_and_shop_time():
    assert card() == [
        "Sotuv: ko'ylak, ko'k, M",
        "5 dona × 150 000 so'm = 750 000 so'm",
        "Hozirgi qoldiq: 10 dona. Tasdiqlash muddati: 00:30",
    ]


def test_restock_and_price_change():
    assert card({"size": ""}, type="restock")[:2] == ["Kirim: ko'ylak, ko'k", "+5 dona"]
    assert card(type="price_change", quantity=None, new_price=200_000)[:2] == [
        "Narx o'zgarishi: ko'ylak, ko'k, M",
        "150 000 so'm → 200 000 so'm",
    ]


@pytest.mark.parametrize(
    ("fields", "text"),
    [
        ({"status": "confirmed"}, "Tasdiqlandi"),
        ({"status": "rejected"}, "Rad etildi"),
        ({"status": "expired"}, "Muddati o'tgan"),
        ({"status": "failed", "failure_reason": "insufficient_stock"}, "hozir 10 dona"),
        ({"status": "failed", "failure_reason": "price_changed"}, "hozir 170 000 so'm"),
    ],
)
def test_status_line(fields, text):
    assert text in card(**fields)[-1]
