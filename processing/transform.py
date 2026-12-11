"""Transformação dos JSON em Panda DataFrames."""

import json
import logging
import argparse
import sys
from pathlib import Path
from datetime import date

import pandas as pd

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
VALIDATED_DIR = PROJECT_ROOT / "data" / "validated"
QUARANTINE_DIR = PROJECT_ROOT / "data" / "quarantine"

"O que não estiver aqui (odds, referees, area, competition...) é descartado."
MATCH_COLUMNS = {
    "id": "match_id",
    "season.id": "season_id",
    "season.startDate": "season_start_date",
    "utcDate": "utc_date",
    "status": "status",
    "matchday": "matchday",
    "stage": "stage",
    "homeTeam.id": "home_team_id",
    "awayTeam.id": "away_team_id",
    "score.winner": "winner",
    "score.duration": "duration",
    "score.fullTime.home": "home_goals",
    "score.fullTime.away": "away_goals",
    "score.halfTime.home": "home_goals_ht",
    "score.halfTime.away": "away_goals_ht",
    "lastUpdated": "last_updated",
}

TEAM_COLUMNS = {
    "id": "team_id",
    "name": "name",
    "shortName": "short_name",
    "tla": "tla",
    "crest": "crest_url",
    "address": "address",
    "website": "website",
    "founded": "founded",
    "clubColors": "club_colors",
    "venue": "venue",
}

STANDING_COLUMNS = {
    "type": "type",
    "stage": "stage",
    "team.id": "team_id",
    "position": "position",
    "playedGames": "played_games",
    "won": "won",
    "draw": "draw",
    "lost": "lost",
    "points": "points",
    "goalsFor": "goals_for",
    "goalsAgainst": "goals_against",
    "goalDifference": "goal_difference",
    "form": "form",
}

NULLABLE_INT_COLUMNS = [
    "matchday", "home_goals", "away_goals", "home_goals_ht", "away_goals_ht",
]

def latest_snapshot(directory: Path, name: str) -> Path:
    files = sorted(directory.glob(f"{name}_*.json"))
    if not files:
        raise FileNotFoundError(f"Sem ficheiros {name}_*.json em {directory}")
    return files[-1]  # o timestamp no nome ordena cronologicamente

def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as file:
        return json.load(file)

def matches_to_dataframe(raw: dict) -> pd.DataFrame:
    df = pd.json_normalize(raw["matches"])
    df = df[list(MATCH_COLUMNS)].rename(columns=MATCH_COLUMNS)

    df["utc_date"] = pd.to_datetime(df["utc_date"], utc=True)
    df["last_updated"] = pd.to_datetime(df["last_updated"], utc=True)

    start_date = pd.to_datetime(df.pop("season_start_date"))
    df["season_year"] = start_date.dt.year

    for column in NULLABLE_INT_COLUMNS:
        df[column] = df[column].astype("Int64")

    return df

def load_all_matches(competition: str = "PL") -> pd.DataFrame:
    frames = []
    for season_dir in sorted((RAW_DIR / competition).iterdir()):
        if not season_dir.is_dir():
            continue
        path = latest_snapshot(season_dir, "matches")
        logger.info("A ler %s", path.relative_to(PROJECT_ROOT))
        frames.append(matches_to_dataframe(load_json(path)))
    return pd.concat(frames, ignore_index=True)

def teams_to_dataframe(raw: dict) -> pd.DataFrame:
    df = pd.json_normalize(raw["teams"])
    df = df[list(TEAM_COLUMNS)].rename(columns=TEAM_COLUMNS)
    df["founded"] = df["founded"].astype("Int64")
    return df

def load_all_teams(competition: str = "PL") -> pd.DataFrame:
    """Lê o snapshot mais recente de equipas de cada época, sem duplicados."""
    frames = []
    for season_dir in sorted((RAW_DIR / competition).iterdir()):
        if not season_dir.is_dir():
            continue
        path = latest_snapshot(season_dir, "teams")
        logger.info("A ler %s", path.relative_to(PROJECT_ROOT))
        frame = teams_to_dataframe(load_json(path))
        frame["season_year"] = int(season_dir.name)
        frames.append(frame)

    teams = pd.concat(frames, ignore_index=True)
    return (
        teams.sort_values("season_year")
        .drop_duplicates("team_id", keep="last")
        .drop(columns="season_year")
        .reset_index(drop=True)
    )

def load_competition(competition: str = "PL") -> pd.DataFrame:
    raw = load_json(latest_snapshot(RAW_DIR / competition, "competition"))
    return pd.DataFrame([{
        "competition_id": raw["id"],
        "code": raw["code"],
        "name": raw["name"],
        "type": raw.get("type"),
    }])

def load_all_seasons(competition: str = "PL") -> pd.DataFrame:
    competition_id = int(load_competition(competition).loc[0, "competition_id"])
    rows = []
    for season_dir in sorted((RAW_DIR / competition).iterdir()):
        if not season_dir.is_dir():
            continue
        raw = load_json(latest_snapshot(season_dir, "matches"))
        season = raw["matches"][0]["season"]
        start = date.fromisoformat(season["startDate"])
        rows.append({
            "season_id": season["id"],
            "competition_id": competition_id,
            "start_year": start.year,
            "start_date": start,
            "end_date": date.fromisoformat(season["endDate"]),
        })
    return pd.DataFrame(rows)

def standings_to_dataframe(raw: dict) -> pd.DataFrame:
    df = pd.json_normalize(raw["standings"], record_path="table", meta=["stage", "type"])
    df = df[list(STANDING_COLUMNS)].rename(columns=STANDING_COLUMNS)
    df["form"] = df["form"].where(df["form"] != "", None)
    df.insert(0, "season_id", raw["season"]["id"])
    return df

def load_all_standings(competition: str = "PL") -> pd.DataFrame:
    frames = []
    for season_dir in sorted((RAW_DIR / competition).iterdir()):
        if not season_dir.is_dir():
            continue
        path = latest_snapshot(season_dir, "standings")
        logger.info("A ler %s", path.relative_to(PROJECT_ROOT))
        frames.append(standings_to_dataframe(load_json(path)))
    return pd.concat(frames, ignore_index=True)

def transform_all(competition: str = "PL") -> dict[str, pd.DataFrame]:
    "Lê o JSON original mais recente e devolve as 5 tabelas"
    return {
        "competitions": load_competition(competition),
        "seasons": load_all_seasons(competition),
        "teams": load_all_teams(competition),
        "matches": load_all_matches(competition),
        "standings": load_all_standings(competition),
    }

def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(
        description="Transforma o JSON original (data/raw/) em tabelas (data/processed/)"
    )
    parser.add_argument("--competition", default="PL", help="código da competição (ex.: PL)")
    args = parser.parse_args()

    output_dir = PROCESSED_DIR / args.competition
    output_dir.mkdir(parents=True, exist_ok=True)

    for name, table in transform_all(args.competition).items():
        path = output_dir / f"{name}.parquet"
        table.to_parquet(path, index=False)
        logger.info("%-12s %5d linhas -> %s", name, len(table), path.relative_to(PROJECT_ROOT))
    return 0

if __name__ == "__main__":
    sys.exit(main())