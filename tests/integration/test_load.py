"Carregamento, idempotência, atualizações e restrições da base de dados."

import pandas as pd
import pytest

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from database.load import LOAD_ORDER, load_table
from database.models import Competition, Match
from tests.integration.dataset import build_tables

EXPECTED_COUNTS = {"competitions": 1, "seasons": 2, "teams": 4, "matches": 8, "api_standings": 12}

def scalar(engine, sql):
    with engine.connect() as connection:
        return connection.execute(text(sql)).scalar_one()

def assert_counts(engine):
    for table, expected in EXPECTED_COUNTS.items():
        assert scalar(engine, f"SELECT count(*) FROM {table}") == expected, table

def test_dataset_is_loaded(db_engine):
    assert_counts(db_engine)

def test_reloading_the_same_data_creates_no_rows(db_engine):
    tables = build_tables()
    with db_engine.begin() as connection:
        for model, name in LOAD_ORDER:
            _, new = load_table(connection, model, tables[name])
            assert new == 0, f"{name}: o recarregamento criou {new} linhas"
    assert_counts(db_engine)

def test_reloading_updates_changed_rows_without_duplicating(db_engine):
    matches = build_tables()["matches"]
    matches.loc[matches["match_id"] == 1001, "home_goals"] = 5
    with db_engine.begin() as connection:
        _, new = load_table(connection, Match, matches)
    assert new == 0
    assert scalar(db_engine, "SELECT home_goals FROM matches WHERE match_id = 1001") == 5
    assert_counts(db_engine)

def test_a_failed_load_is_rolled_back_entirely(db_engine):
    new_competition = pd.DataFrame([
        {"competition_id": 9999, "code": "XX", "name": "Test League", "type": "LEAGUE"},
    ])
    bad_matches = build_tables()["matches"]
    bad_matches.loc[bad_matches["match_id"] == 1001, "home_team_id"] = 424242

    with pytest.raises(IntegrityError):
        with db_engine.begin() as connection:
            load_table(connection, Competition, new_competition)
            load_table(connection, Match, bad_matches)

    assert scalar(db_engine, "SELECT count(*) FROM competitions WHERE competition_id = 9999") == 0

@pytest.mark.parametrize("statement", [
    "UPDATE matches SET home_goals = -1 WHERE match_id = 1001",              # golos negativos
    "UPDATE matches SET away_team_id = home_team_id WHERE match_id = 1001",  # equipas iguais
    "UPDATE matches SET winner = 'NOBODY' WHERE match_id = 1001",            # vencedor inválido
    "UPDATE matches SET home_team_id = 424242 WHERE match_id = 1001",        # chave estrangeira
    "INSERT INTO seasons (season_id, competition_id, start_year, start_date, end_date) "
    "VALUES (300, 2021, 2024, '2024-08-16', '2025-05-25')",                  # época repetida
])

def test_the_database_defends_itself(db_engine, statement):
    with pytest.raises(IntegrityError):
        with db_engine.begin() as connection:
            connection.execute(text(statement))

def test_status_has_no_check_constraint(db_engine):
    with db_engine.begin() as connection:
        connection.execute(text("UPDATE matches SET status = 'POSTPONED' WHERE match_id = 2002"))
    assert scalar(db_engine, "SELECT status FROM matches WHERE match_id = 2002") == "POSTPONED"