"Extração de dados da football-data.org para ficheiros JSON em data/raw/."

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from ingestion.api_client import FootballDataClient, FootballDataError

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
LOG_DIR = PROJECT_ROOT / "logs"

DEFAULT_COMPETITION = "PL"
DEFAULT_SEASONS = [2023, 2024, 2025, 2026]

def save_raw(data: dict, directory: Path, name: str, timestamp: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}_{timestamp}.json"
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    return path


def fetch_and_save(
    label: str,
    directory: Path,
    name: str,
    timestamp: str,
    failures: list[str],
    fetch,
    *args,
) -> dict | None:
    try:
        data = fetch(*args)
    except FootballDataError as error:
        logger.error("Falhou %s: %s", label, error)
        failures.append(label)
        return None

    path = save_raw(data, directory, name, timestamp)
    logger.info("Guardado %s -> %s", label, path.relative_to(PROJECT_ROOT))
    return data

def current_season_year(competition: dict) -> int:
    return int(competition["currentSeason"]["startDate"][:4])

def extract_competition(
    client: FootballDataClient, code: str, seasons: list[int] | None, timestamp: str
) -> list[str]:
    "seasons=None significa 'só a época em curso'"
    failures: list[str] = []
    competition_dir = RAW_DIR / code

    competition = fetch_and_save(
        f"{code} competition", competition_dir, "competition", timestamp,
        failures, client.get_competition, code,
    )

    if seasons is None:
        if competition is None:
            logger.error("Sem a competição não se sabe qual é a época em curso")
            return failures
        seasons = [current_season_year(competition)]
        logger.info("Época em curso: %d", seasons[0])

    for season in seasons:
        season_dir = competition_dir / str(season)
        logger.info("A extrair %s, época %d", code, season)
        fetch_and_save(
            f"{code} {season} teams", season_dir, "teams", timestamp,
            failures, client.get_teams, code, season,
        )
        fetch_and_save(
            f"{code} {season} matches", season_dir, "matches", timestamp,
            failures, client.get_matches, code, season,
        )
        fetch_and_save(
            f"{code} {season} standings", season_dir, "standings", timestamp,
            failures, client.get_standings, code, season,
        )

    return failures

def setup_logging() -> None:
    LOG_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(LOG_DIR / "extract.log", encoding="utf-8"),
        ],
    )

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extrai dados da football-data.org para data/raw/"
    )
    parser.add_argument("--competition", default=DEFAULT_COMPETITION,
                        help="código da competição (ex.: PL)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--seasons", nargs="+", type=int, default=None,
                       help="anos de início das épocas (ex.: 2023 2024)")
    group.add_argument("--only-current", action="store_true",
                       help="só a época em curso (4 pedidos em vez de 13)")
    return parser.parse_args()

def main() -> int:
    setup_logging()
    args = parse_args()
    seasons = None if args.only_current else (args.seasons or DEFAULT_SEASONS)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    logger.info("Início: competição=%s épocas=%s",
                args.competition, "em curso" if seasons is None else seasons)
    client = FootballDataClient()
    failures = extract_competition(client, args.competition, seasons, timestamp)

    if failures:
        logger.error("Concluído com %d falha(s): %s", len(failures), failures)
        return 1

    logger.info("Extração concluída sem erros")
    return 0

if __name__ == "__main__":
    sys.exit(main())