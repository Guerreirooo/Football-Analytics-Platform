import os
import pytest

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from analytics.statistics import apply_views
from database.load import LOAD_ORDER, load_table
from database.models import Base
from tests.integration.dataset import build_tables
from database.connection import CONNECT_TIMEOUT_SECONDS, build_url, get_engine

TEST_DB = "football_test"  # Os testes nunca escrevem na base de dados real

def _unavailable(reason: str):
    if os.getenv("CI"):
        pytest.fail(reason, pytrace=False)
    pytest.skip(reason)

@pytest.fixture(scope="session")
def test_database():
    try:
        base_url = build_url()
    except ValueError as error:
        _unavailable(f"Variáveis POSTGRES_* em falta: {error}")

    admin = create_engine(
        base_url.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
        connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
    )

    try:
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)"))
            connection.execute(text(f"CREATE DATABASE {TEST_DB}"))
    except OperationalError as error:
        admin.dispose()
        _unavailable(f"PostgreSQL indisponível em {base_url.host}:{base_url.port} ({error.orig})")

    yield TEST_DB

    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)"))
    admin.dispose()


@pytest.fixture
def db_engine(test_database, monkeypatch):
    monkeypatch.setenv("POSTGRES_DB", test_database)
    get_engine.cache_clear()
    engine = get_engine()
    assert engine.url.database == TEST_DB

    Base.metadata.create_all(engine)
    apply_views()

    tables = build_tables()
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE api_standings, matches, teams, seasons, competitions"))
        for model, name in LOAD_ORDER:
            load_table(connection, model, tables[name])

    yield engine
    engine.dispose()
    get_engine.cache_clear()