from alembic import command
from sqlalchemy import inspect


def test_migration_goes_down_and_up_and_matches_models(clean_engine, alembic_config):
    command.downgrade(alembic_config, "base")
    assert set(inspect(clean_engine).get_table_names()) == {"alembic_version"}

    command.upgrade(alembic_config, "head")
    # Jadval yoki ustun o'zgarib, migratsiya unutilgan bo'lsa, xato beradi.
    # CHECK cheklovlarini solishtirmaydi: asosiylari test_stock.py da tekshiriladi.
    command.check(alembic_config)
