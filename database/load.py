"Carrega os dados validados no PostgreSQL. Pode correr N vezes."

import argparse
import logging
import sys

import numpy as np
import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from database.connection import get_engine
from database.models import ApiStanding, Base, Competition, Match, Season, Team
from processing.transform import VALIDATED_DIR

logger = logging.getLogger(__name__)

BATCH_SIZE = 500

"A ordem respeita as chaves estrangeiras"
LOAD_ORDER = [
    (Competition, "competitions"),
    (Season, "seasons"),
    (Team, "teams"),
    (Match, "matches"),
    (ApiStanding, "standings"),
]

def _clean(value):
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
    before = count_rows(connection, model)
    upsert(connection, model, to_records(df))
    return len(df), count_rows(connection, model) - before

def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Carrega data/validated/ no PostgreSQL")
    parser.add_argument("--competition", default="PL", help="código da competição (ex.: PL)")
    args = parser.parse_args()

    source = VALIDATED_DIR / args.competition
    if not source.exists():
        logger.error("Não existe %s: corre primeiro a validação (python -m processing.validation)", source)
        return 1

    tables = {name: pd.read_parquet(source / f"{name}.parquet") for _, name in LOAD_ORDER}
    tables["matches"] = tables["matches"].drop(columns="season_year")

    engine = get_engine()
    Base.metadata.create_all(engine)  # cria só o que ainda não existe

    with engine.begin() as connection:  # uma transação: tudo ou nada
        for model, name in LOAD_ORDER:
            sent, new = load_table(connection, model, tables[name])
            logger.info("%-14s enviados=%-5d novos=%d", model.__tablename__, sent, new)
    return 0

if __name__ == "__main__":
    sys.exit(main())