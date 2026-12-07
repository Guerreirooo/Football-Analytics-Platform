"Camada analítica: executa as queries SQL no PostgreSQL."

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from database.connection import get_engine

logger = logging.getLogger(__name__)

SQL_DIR = Path(__file__).resolve().parent / "sql"
VIEW_FILES = ["v_team_matches.sql", "v_team_season_stats.sql", "v_season_status.sql"]

def read_sql_file(name: str) -> str:
    return (SQL_DIR / name).read_text(encoding="utf-8")

def apply_views() -> None:
    with get_engine().begin() as connection:
        for name in VIEW_FILES:
            connection.execute(text(read_sql_file(name)))
    logger.info("Vistas aplicadas")

def run_query(sql_file: str, **params) -> pd.DataFrame:
    query = text(read_sql_file(sql_file))
    with get_engine().connect() as connection:
        return pd.read_sql_query(query, connection, params=params or None)

def list_seasons(competition_code: str = "PL") -> list[int]:
    query = text(
        "SELECT s.start_year FROM seasons s "
        "JOIN competitions c USING (competition_id) "
        "WHERE c.code = :code ORDER BY s.start_year"
    )
    with get_engine().connect() as connection:
        return list(connection.execute(query, {"code": competition_code}).scalars())

def season_table(season_year: int, competition_code: str = "PL") -> pd.DataFrame:
    "Classificação calculada a partir dos jogos terminados de uma época."
    table = run_query("season_table.sql", code=competition_code, year=season_year)
    table.index = range(1, len(table) + 1)
    table.index.name = "pos"
    return table

def home_away(season_year: int, competition_code: str = "PL") -> pd.DataFrame:
    return run_query("home_away.sql", code=competition_code, year=season_year)

def home_advantage(competition_code: str = "PL") -> pd.DataFrame:
    return run_query("home_advantage.sql", code=competition_code)

def rankings(season_year: int, competition_code: str = "PL") -> pd.DataFrame:
    return run_query("rankings.sql", code=competition_code, year=season_year)

def evolution(season_year: int, competition_code: str = "PL") -> pd.DataFrame:
    return run_query("evolution.sql", code=competition_code, year=season_year)

def compare_with_api() -> tuple[pd.DataFrame, pd.DataFrame]:
    "Devolve (diferenças nos valores, diferenças nas posições) face à API."
    return run_query("standings_diff.sql"), run_query("position_diff.sql")

def check_evolution(season_year: int, competition_code: str = "PL") -> bool:
    "Os pontos na última jornada da evolução têm de igualar a classificação final."
    evo = evolution(season_year, competition_code)
    last = evo[evo["matchday"] == evo["matchday"].max()].set_index("team")["points"]
    final = season_table(season_year, competition_code).set_index("team")["points"]
    return bool((last == final.reindex(last.index)).all()) and len(last) == len(final)

def season_status(competition_code: str = "PL") -> pd.DataFrame:
    query = text(
        "SELECT s.start_year, ss.finished, ss.total, ss.is_closed "
        "FROM v_season_status ss "
        "JOIN seasons s USING (season_id) "
        "JOIN competitions c USING (competition_id) "
        "WHERE c.code = :code ORDER BY s.start_year"
    )
    with get_engine().connect() as connection:
        return pd.read_sql_query(query, connection, params={"code": competition_code})

def run_compare(competition_code: str) -> int:
    status = season_status(competition_code)
    stats_diff, position_diff = compare_with_api()
    problems = 0

    print("== Estado das épocas ==")
    for row in status.itertuples():
        state = "fechada, reconciliada" if row.is_closed else "EM CURSO, ignorada na reconciliação"
        print(f"{row.start_year}: {row.finished}/{row.total} jogos terminados ({state})")

    print("\n== Valores: classificação da API vs calculada (épocas fechadas) ==")
    if stats_diff.empty:
        print("OK: sem diferenças")
    else:
        problems += len(stats_diff)
        print(stats_diff.to_string(index=False))

    print("\n== Posições: API vs calculadas (épocas fechadas) ==")
    if position_diff.empty:
        print("OK: sem diferenças")
    else:
        problems += len(position_diff)
        print(position_diff.to_string(index=False))

    print("\n== Última jornada da evolução vs classificação final ==")
    for year in list_seasons(competition_code):
        ok = check_evolution(year, competition_code)
        print(f"{year}: {'OK' if ok else 'DIFERENTE'}")
        problems += 0 if ok else 1

    return 1 if problems else 0

def build_parser() -> argparse.ArgumentParser:
    competition_args = argparse.ArgumentParser(add_help=False)
    competition_args.add_argument("--competition", default="PL", help="código (ex.: PL)")

    season_args = argparse.ArgumentParser(add_help=False, parents=[competition_args])
    season_args.add_argument("--season", type=int, default=2024, help="ano de início da época")

    parser = argparse.ArgumentParser(description="Camada analítica do Football Analytics Platform")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("table", parents=[season_args], help="classificação calculada")
    sub.add_parser("home-away", parents=[season_args], help="desempenho em casa e fora")
    sub.add_parser("rankings", parents=[season_args], help="rankings de ataque e defesa")
    evo = sub.add_parser("evolution", parents=[season_args], help="evolução jornada a jornada")
    evo.add_argument("--team", help="mostra só esta equipa (ex.: Liverpool)")
    sub.add_parser("home-advantage", parents=[competition_args], help="vantagem de casa por época")
    sub.add_parser("compare", parents=[competition_args], help="reconciliação com a API")
    return parser

def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = build_parser().parse_args()
    apply_views()

    if args.command == "table":
        print(season_table(args.season, args.competition).to_string())
    elif args.command == "home-away":
        print(home_away(args.season, args.competition).to_string(index=False))
    elif args.command == "rankings":
        print(rankings(args.season, args.competition).to_string(index=False))
    elif args.command == "home-advantage":
        print(home_advantage(args.competition).to_string(index=False))
    elif args.command == "evolution":
        evo = evolution(args.season, args.competition)
        if args.team:
            evo = evo[evo["team"].str.contains(args.team, case=False, regex=False)]
            if evo.empty:
                print(f"Nenhuma equipa corresponde a '{args.team}'")
                return 1
        else:
            evo = evo[evo["pos"] == 1][["matchday", "team", "points"]]  # líder a cada jornada
        print(evo.to_string(index=False))
    elif args.command == "compare":
        return run_compare(args.competition)
    return 0

if __name__ == "__main__":
    sys.exit(main())