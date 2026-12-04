"Carrega os dados validados no PostgreSQL."

import logging
import sys

import numpy as np
import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from database.connection import get_engine
from database.models import ApiStanding, Base, Competition, Match, Season, Team
from processing.transform import (
    PROJECT_ROOT, load_all_matches, load_all_seasons, load_all_standings,
    load_all_teams, load_competition,
)
from processing.validation import validate_matches, validate_teams

logger = logging.getLogger(__name__)

BATCH_SIZE = 500
QUARANTINE_DIR = PROJECT_ROOT / "data" / "quarantine"

def _clean(value):
    "Converte os tipos do Pandas em tipos Python"
    if pd.isna(value):
        return None  # NaN, NaT e pd.NA passam a NULL
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    if isinstance(value, np.generic):
        return value.item()
    return value

def to_records(df: pd.DataFrame) -> list[dict]:
    return [
        {column: _clean(value) for column, value in row.items()}
        for row in df.to_dict("records")
    ]

def upsert(connection, model, rows: list[dict]) -> None:
    "INSERT ... ON CONFLICT (chave primária) DO UPDATE, em lotes."
    table = model.__table__
    pk_columns = [column.name for column in table.primary_key.columns]
    update_columns = [c.name for c in table.columns if c.name not in pk_columns]

    for start in range(0, len(rows), BATCH_SIZE):
        statement = pg_insert(table).values(rows[start:start + BATCH_SIZE])
        statement = statement.on_conflict_do_update(
            index_elements=pk_columns,
            set_={name: statement.excluded[name] for name in update_columns},
        )
        connection.execute(statement)

def count_rows(connection, model) -> int:
    return connection.execute(select(func.count()).select_from(model.__table__)).scalar_one()

def load_table(connection, model, df: pd.DataFrame) -> tuple[int, int]:
    "Faz upsert de um DataFrame. Devolve (linhas enviadas, linhas novas)."
    before = count_rows(connection, model)
    upsert(connection, model, to_records(df))
    return len(df), count_rows(connection, model) - before

def save_quarantine(name: str, rejected: pd.DataFrame) -> None:
    if rejected.empty:
        return
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
    path = QUARANTINE_DIR / f"{name}_rejected.csv"
    rejected.to_csv(path, index=False)
    logger.warning("%d %s rejeitados, guardados em %s", len(rejected), name, path)

def main(competition: str = "PL") -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    teams = validate_teams(load_all_teams(competition))
    matches = validate_matches(load_all_matches(competition), set(teams.valid["team_id"]))
    save_quarantine("teams", teams.rejected)
    save_quarantine("matches", matches.rejected)

    tables = [
        (Competition, load_competition(competition)),
        (Season, load_all_seasons(competition)),
        (Team, teams.valid),
        (Match, matches.valid.drop(columns="season_year")),
        (ApiStanding, load_all_standings(competition)),
    ]

    engine = get_engine()
    Base.metadata.create_all(engine)  

    with engine.begin() as connection:
        for model, df in tables:
            sent, new = load_table(connection, model, df)
            logger.info("%-14s enviados=%-5d novos=%d", model.__tablename__, sent, new)

    return 0

if __name__ == "__main__":
    sys.exit(main())