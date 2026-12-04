"Executa as queries SQL no PostgreSQL."""

import argparse
import logging
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from database.connection import get_engine

logger = logging.getLogger(__name__)

SQL_DIR = Path(__file__).resolve().parent / "sql"

def read_sql_file(name: str) -> str:
    return (SQL_DIR / name).read_text(encoding="utf-8")

def apply_views() -> None:
    with get_engine().begin() as connection:
        connection.execute(text(read_sql_file("v_team_matches.sql")))
    logger.info("Vistas aplicadas")

def season_table(season_year: int, competition_code: str = "PL") -> pd.DataFrame:
    "Classificação calculada a partir dos jogos terminados de uma época."
    query = text(read_sql_file("season_table.sql"))
    with get_engine().connect() as connection:
        table = pd.read_sql_query(
            query, connection, params={"code": competition_code, "year": season_year}
        )
    table.index = range(1, len(table) + 1)  #Posição na tabela
    table.index.name = "pos"
    return table

def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Classificação calculada de uma época")
    parser.add_argument("--season", type=int, default=2024, help="ano de início da época")
    parser.add_argument("--competition", default="PL", help="código da competição")
    args = parser.parse_args()

    apply_views()
    print(season_table(args.season, args.competition).to_string())

if __name__ == "__main__":
    main()