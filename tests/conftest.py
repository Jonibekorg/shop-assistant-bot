"""Testlar alohida PostgreSQL bazasida ishlaydi, sxemani Alembic yaratadi."""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.orm import Session

from app.config import ROOT, get_settings
from app.db.models import (
    ActionType,
    Base,
    MovementReason,
    PendingAction,
    Product,
    StockMovement,
)


@pytest.fixture(scope="session")
def database_url() -> str:
    settings = get_settings()
    if not settings.test_database_url:
        pytest.exit("TEST_DATABASE_URL .env da yozilmagan", returncode=1)
    name = make_url(settings.test_database_url).database or ""
    # Testlar jadvallarni tozalaydi: asosiy bazaga hech qachon ulanmasin.
    if not name.endswith("_test") or name == make_url(settings.database_url).database:
        pytest.exit("Test bazasining nomi `_test` bilan tugashi kerak", returncode=1)
    return settings.test_database_url


@pytest.fixture(scope="session")
def alembic_config(database_url: str) -> Config:
    config = Config(ROOT / "alembic.ini")
    config.attributes["url"] = database_url
    return config


@pytest.fixture(scope="session")
def engine(database_url: str, alembic_config: Config) -> Iterator[Engine]:
    command.upgrade(alembic_config, "head")
    # lock_timeout: qulf xatosi bo'lsa, test osilib qolmasdan yiqiladi.
    engine = create_engine(database_url, connect_args={"options": "-c lock_timeout=5000"})
    yield engine
    engine.dispose()


@pytest.fixture
def clean_engine(engine: Engine) -> Engine:
    """Haqiqiy commit kerak bo'lgan testlar uchun bo'sh jadvallar."""
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY"))
    return engine


@pytest.fixture
def session(clean_engine: Engine) -> Iterator[Session]:
    with Session(clean_engine) as session:
        yield session


@pytest.fixture
def make_product(session: Session) -> Callable[..., Product]:
    def make(**fields) -> Product:
        defaults = {
            "name_uz": "ko'ylak",
            "name_ru": "рубашка",
            "size": "M",
            "color_uz": "ko'k",
            "color_ru": "синий",
            "price": 150_000,
            "stock": 10,
        }
        product = Product(**defaults | fields)
        session.add(product)
        session.flush()
        if product.stock:
            session.add(
                StockMovement(
                    product_id=product.id, delta=product.stock, reason=MovementReason.INITIAL
                )
            )
        session.commit()
        return product

    return make


@pytest.fixture
def make_action(session: Session) -> Callable[..., int]:
    """Taklif yaratadi va uning id'sini qaytaradi."""

    def make(product: Product, type: ActionType = ActionType.SALE, quantity: int = 1) -> int:
        action = PendingAction(
            telegram_id=1,
            type=type,
            product_id=product.id,
            quantity=quantity,
            unit_price=product.price,
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
        )
        session.add(action)
        session.commit()
        return action.id

    return make
