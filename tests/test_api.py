from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.api.main import create_app
from app.config import Settings
from app.db.models import PendingAction, Product, Sale
from app.llm.base import LLMError, ModelReply, ToolCall
from app.llm.fake import FakeModel

SECRET = "test-kalit-" + "x" * 32
OWNER, PARTNER, STRANGER = 101, 102, 999


def make_settings(**fields):
    # _env_file=None: test natijasi egasining .env fayliga bog'liq bo'lmasin.
    defaults = {"database_url": "x", "api_secret": SECRET, "allowed_telegram_ids": "101, 102"}
    return Settings(_env_file=None, **defaults | fields)


def headers(telegram_id=OWNER, secret=SECRET):
    return {"X-API-Secret": secret, "X-Telegram-Id": str(telegram_id)}


@pytest.fixture
def model():
    return FakeModel()


@pytest.fixture
def client(clean_engine, model):
    app = create_app(make_settings(), sessionmaker(clean_engine), model)
    return TestClient(app, headers=headers())


@pytest.fixture
def propose(client):
    def propose(**body):
        response = client.post("/actions", json=body)
        assert response.status_code == 201, response.text
        return response.json()

    return propose


def test_propose_then_confirm_twice(client, session, make_product, propose):
    product = make_product(stock=10, price=150_000)

    proposal = propose(type="sale", product_id=product.id, quantity=4)
    assert proposal["status"] == "pending"
    assert "600 000 so'm" in proposal["text"]
    session.refresh(product)
    assert product.stock == 10

    first, second = (client.post(f"/actions/{proposal['id']}/confirm") for _ in range(2))

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert first.json()["status"] == "confirmed"
    session.expire_all()
    assert product.stock == 6
    assert session.scalar(select(func.count()).select_from(Sale)) == 1


def test_restock_price_change_and_reject(client, session, make_product, propose):
    product = make_product(stock=1, price=100)
    restock = propose(type="restock", product_id=product.id, quantity=5)
    price = propose(type="price_change", product_id=product.id, new_price=200)
    rejected = propose(type="restock", product_id=product.id, quantity=50)

    assert client.post(f"/actions/{restock['id']}/confirm").json()["status"] == "confirmed"
    assert client.post(f"/actions/{price['id']}/confirm").json()["status"] == "confirmed"
    assert client.post(f"/actions/{rejected['id']}/reject").json()["status"] == "rejected"

    session.refresh(product)
    assert (product.stock, product.price) == (6, 200)


def test_card_warns_about_another_open_proposal(client, make_product, propose):
    """Egasi sonini tuzatdi: ikkalasini ham tasdiqlab yubormasin."""
    product, other = make_product(), make_product(size="L")
    first = propose(type="sale", product_id=product.id, quantity=1)
    propose(type="restock", product_id=product.id, quantity=7)
    propose(type="sale", product_id=other.id, quantity=8)
    assert "boshqa ochiq taklif" not in first["text"]

    second = propose(type="sale", product_id=product.id, quantity=2)
    assert "boshqa ochiq taklif ham bor: 1 dona × 150 000 so'm = 150 000 so'm." in second["text"]

    # Yakunlangan karta ogohlantirmaydi, rad etilgan taklif keyingi kartada chiqmaydi.
    rejected = client.post(f"/actions/{first['id']}/reject").json()
    assert "boshqa ochiq taklif" not in rejected["text"]
    third = propose(type="sale", product_id=product.id, quantity=3)
    assert "bor: 2 dona × 150 000 so'm = 300 000 so'm." in third["text"]


def test_failed_and_expired_results_are_saved(client, session, make_product, propose):
    """Bu holatlar xato bilan qaytsa, tranzaksiya bekor bo'lib, holat yo'qolardi."""
    product = make_product(stock=5)
    failed = propose(type="sale", product_id=product.id, quantity=5)
    expired = propose(type="sale", product_id=product.id, quantity=1)
    session.get(Product, product.id).stock = 2
    session.get(PendingAction, expired["id"]).expires_at = datetime.now(UTC) - timedelta(seconds=1)
    session.commit()

    response = client.post(f"/actions/{failed['id']}/confirm")
    assert response.status_code == 200
    assert response.json()["failure_reason"] == "insufficient_stock"
    assert "hozir 2 dona" in response.json()["text"]
    assert client.post(f"/actions/{expired['id']}/confirm").json()["status"] == "expired"

    session.expire_all()
    assert session.get(PendingAction, failed["id"]).status == "failed"
    assert session.get(PendingAction, expired["id"]).status == "expired"


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ({"type": "sale", "quantity": 11}, 409),
        ({"type": "price_change", "new_price": 150_000}, 409),
        ({"type": "sale", "quantity": 1, "product_id": 999}, 404),
        ({"type": "sale", "quantity": 1, "product_id": 10**30}, 404),
        ({"type": "sale", "quantity": 0}, 422),
        ({"type": "restock", "quantity": 10**10}, 422),
        ({"type": "sale", "quantity": True}, 422),
        ({"type": "sale", "quantity": 1, "unit_price": 1}, 422),
        ({"type": "sale", "quantity": 1, "telegram_id": PARTNER}, 422),
        ({"type": "delete"}, 422),
    ],
)
def test_bad_proposals(client, session, make_product, body, code):
    product = make_product(stock=10, price=150_000)
    response = client.post("/actions", json={"product_id": product.id} | body)
    assert response.status_code == code, response.text
    assert session.scalar(select(func.count()).select_from(PendingAction)) == 0


@pytest.mark.parametrize("action_id", [999, 10**30])
def test_unknown_action(client, action_id):
    for press in ("confirm", "reject"):
        assert client.post(f"/actions/{action_id}/{press}").status_code == 404


@pytest.mark.parametrize(
    ("sent", "code"),
    [
        ({}, 401),
        (headers(secret=""), 401),
        (headers(secret="boshqa"), 401),
        ({"X-API-Secret": "калит".encode(), "X-Telegram-Id": str(OWNER)}, 401),
        ({"X-API-Secret": SECRET}, 403),
        (headers(STRANGER), 403),
        (headers("abc"), 403),
    ],
)
def test_every_route_checks_secret_and_telegram_id(
    client, model, make_product, propose, sent, code
):
    product = make_product()
    body = {"type": "sale", "product_id": product.id, "quantity": 1}
    action_id = propose(**body)["id"]
    client.headers.clear()

    assert client.post("/actions", json=body, headers=sent).status_code == code
    for press in ("confirm", "reject"):
        assert client.post(f"/actions/{action_id}/{press}", headers=sent).status_code == code
    assert client.post("/messages", json={"text": "salom"}, headers=sent).status_code == code
    assert model.requests == []


def test_other_allowed_user_cannot_decide(client, make_product, propose):
    action = propose(type="sale", product_id=make_product().id, quantity=1)
    url = f"/actions/{action['id']}/confirm"
    assert client.post(url, headers=headers(PARTNER)).status_code == 404
    assert client.post(url).json()["status"] == "confirmed"


@pytest.mark.parametrize(
    "fields", [{"api_secret": ""}, {"api_secret": "qisqa"}, {"allowed_telegram_ids": " , "}]
)
def test_api_does_not_start_unprotected(clean_engine, fields):
    with pytest.raises(RuntimeError):
        create_app(make_settings(**fields), sessionmaker(clean_engine), FakeModel())


def test_api_does_not_start_without_model_key(clean_engine):
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        create_app(make_settings(), sessionmaker(clean_engine))


def test_message_returns_card_that_can_be_confirmed(client, session, model, make_product):
    product = make_product(stock=10, price=150_000)
    arguments = {"name": "ko'ylak", "color": "ko'k", "size": "M", "quantity": 2}
    model.replies = [
        ModelReply(tool_calls=(ToolCall("c1", "propose_sale", arguments),)),
        ModelReply(text="Kartani tekshiring."),
    ]

    response = client.post("/messages", json={"text": "2 ta ko'k ko'ylak M sotildi"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["text"], body["reports"]) == ("Kartani tekshiring.", [])
    [action] = body["actions"]
    assert action["status"] == "pending"
    assert "300 000 so'm" in action["text"]
    session.refresh(product)
    assert product.stock == 10

    assert client.post(f"/actions/{action['id']}/confirm").json()["status"] == "confirmed"
    session.refresh(product)
    assert product.stock == 8


def test_model_failure_is_503(client, model):
    model.replies = [LLMError("RateLimitError (status=429)")]
    response = client.post("/messages", json={"text": "salom"})
    assert response.status_code == 503
    assert "429" not in response.text


@pytest.mark.parametrize("text", ["", "   ", "a" * 1001, "a\x00b", None])
def test_bad_messages_never_reach_the_model(client, model, text):
    assert client.post("/messages", json={"text": text}).status_code == 422
    assert model.requests == []


def test_telegram_ids_are_read_from_environment(monkeypatch):
    monkeypatch.setenv("ALLOWED_TELEGRAM_IDS", "5, 7")
    monkeypatch.setenv("DATABASE_URL", "x")
    assert Settings(_env_file=None).allowed_telegram_ids == {5, 7}


def test_health_needs_no_key_and_does_not_call_the_model(clean_engine, model):
    app = create_app(make_settings(), sessionmaker(clean_engine), model)
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert model.requests == []


def test_health_fails_without_database(model):
    dead = create_engine("postgresql+psycopg://x:x@127.0.0.1:1/x")
    app = create_app(make_settings(), sessionmaker(dead), model)

    assert TestClient(app).get("/health").status_code == 503
