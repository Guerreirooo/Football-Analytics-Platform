import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd
import argparse
import shutil
import sys

from processing.transform import PROCESSED_DIR, QUARANTINE_DIR, VALIDATED_DIR

logger = logging.getLogger(__name__)

REQUIRED_MATCH_COLUMNS = [
    "match_id", "season_year", "utc_date", "status", "home_team_id", "away_team_id",
]
REQUIRED_TEAM_COLUMNS = ["team_id", "name"]

OBSERVED_STATUSES = {"FINISHED", "TIMED"}

PASS_THROUGH = ["competitions", "seasons", "standings"]

@dataclass
class ValidationResult:
    valid: pd.DataFrame
    rejected: pd.DataFrame

def _as_bool(mask: pd.Series) -> pd.Series:
    return mask.fillna(False).astype(bool)

def _apply_rules(df: pd.DataFrame, rules: dict[str, pd.Series]) -> ValidationResult:
    failed = pd.DataFrame({name: _as_bool(mask) for name, mask in rules.items()})

    for name, count in failed.sum().items():
        if count:
            logger.warning("Regra '%s': %d registo(s) inválido(s)", name, count)

    invalid = failed.any(axis=1)
    rejected = df[invalid].copy()
    if invalid.any():
        rejected["reject_reason"] = failed[invalid].apply(
            lambda row: ",".join(row.index[row.to_numpy()]), axis=1
        )
    else:
        rejected["reject_reason"] = pd.Series(dtype="str")

    return ValidationResult(valid=df[~invalid].copy(), rejected=rejected)


def validate_teams(teams: pd.DataFrame) -> ValidationResult:
    rules = {
        "missing_required_field": teams[REQUIRED_TEAM_COLUMNS].isna().any(axis=1),
        "duplicate_team_id": teams["team_id"].duplicated(keep=False),
    }
    return _apply_rules(teams, rules)

def validate_matches(matches: pd.DataFrame, team_ids: set[int]) -> ValidationResult:
    finished = matches["status"] == "FINISHED"
    has_score = matches[["home_goals", "away_goals"]].notna().all(axis=1)

    home_win = _as_bool(matches["home_goals"] > matches["away_goals"]).to_numpy()
    away_win = _as_bool(matches["home_goals"] < matches["away_goals"]).to_numpy()
    expected_winner = np.select(
        [home_win, away_win], ["HOME_TEAM", "AWAY_TEAM"], default="DRAW"
    )

    rules = {
        "missing_required_field": matches[REQUIRED_MATCH_COLUMNS].isna().any(axis=1),
        "duplicate_match_id": matches["match_id"].duplicated(keep=False),
        "same_home_and_away_team": matches["home_team_id"] == matches["away_team_id"],
        "unknown_team": ~(
            matches["home_team_id"].isin(team_ids)
            & matches["away_team_id"].isin(team_ids)
        ),
        "finished_without_score": finished & ~has_score,
        "negative_goals": (matches["home_goals"] < 0) | (matches["away_goals"] < 0),
        "winner_mismatch": finished & has_score & (matches["winner"] != expected_winner),
        "halftime_exceeds_fulltime": finished
        & (
            (matches["home_goals_ht"] > matches["home_goals"])
            | (matches["away_goals_ht"] > matches["away_goals"])
        ),
    }

    unexpected = set(matches["status"].dropna().unique()) - OBSERVED_STATUSES
    if unexpected:
        logger.warning("Estados ainda não vistos (aceites): %s", sorted(unexpected))

    return _apply_rules(matches, rules)

def save_quarantine(name: str, rejected: pd.DataFrame) -> None:
    path = QUARANTINE_DIR / f"{name}_rejected.csv"
    if rejected.empty:
        path.unlink(missing_ok=True)  # não deixar lixo de execuções anteriores
        return
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
    rejected.to_csv(path, index=False)
    logger.warning("%d registos de '%s' rejeitados -> %s", len(rejected), name, path)

def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(
        description="Valida data/processed/ e escreve as tabelas aprovadas em data/validated/"
    )
    parser.add_argument("--competition", default="PL", help="código da competição (ex.: PL)")
    parser.add_argument("--max-rejected", type=int, default=0,
                        help="máximo de registos rejeitados tolerado (omissão: 0)")
    args = parser.parse_args()

    source = PROCESSED_DIR / args.competition
    target = VALIDATED_DIR / args.competition

    if target.exists():
        shutil.rmtree(target)

    teams = validate_teams(pd.read_parquet(source / "teams.parquet"))
    matches = validate_matches(
        pd.read_parquet(source / "matches.parquet"), set(teams.valid["team_id"])
    )
    save_quarantine("teams", teams.rejected)
    save_quarantine("matches", matches.rejected)

    rejected = len(teams.rejected) + len(matches.rejected)
    logger.info("Equipas: %d válidas, %d rejeitadas", len(teams.valid), len(teams.rejected))
    logger.info("Jogos:   %d válidos, %d rejeitados", len(matches.valid), len(matches.rejected))

    if rejected > args.max_rejected:
        logger.error(
            "%d registos rejeitados (máximo tolerado: %d): nada foi escrito em %s",
            rejected, args.max_rejected, target,
        )
        return 1

    target.mkdir(parents=True)
    teams.valid.to_parquet(target / "teams.parquet", index=False)
    matches.valid.to_parquet(target / "matches.parquet", index=False)
    for name in PASS_THROUGH:
        shutil.copy2(source / f"{name}.parquet", target / f"{name}.parquet")
    logger.info("Validação concluída -> %s", target)
    return 0

if __name__ == "__main__":
    sys.exit(main())