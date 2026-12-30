"""Asosiy va test bazasini yaratadi (bo'lmasa). Hech narsani o'chirmaydi.

Ishga tushirish: python -m app.db.create
"""

from sqlalchemy import create_engine, make_url, text

from app.config import get_settings


def ensure_database(url: str) -> bool:
    """Baza yangi yaratilgan bo'lsa True qaytaradi."""
    target = make_url(url)
    engine = create_engine(target.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as connection:
            exists = connection.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": target.database},
            )
            if exists:
                return False
            name = engine.dialect.identifier_preparer.quote(target.database)
            connection.execute(text(f"CREATE DATABASE {name}"))
            return True
    finally:
        engine.dispose()


def main() -> None:
    settings = get_settings()
    for url in filter(None, (settings.database_url, settings.test_database_url)):
        created = ensure_database(url)
        print(f"{make_url(url).database}: {'yaratildi' if created else 'allaqachon bor'}")


if __name__ == "__main__":
    main()
