import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd

from processing.transform import load_all_matches, load_all_teams

logger = logging.getLogger(__name__)

REQUIRED_MATCH_COLUMNS = [
    "match_id", "season_year", "utc_date", "status", "home_team_id", "away_team_id",
]
REQUIRED_TEAM_COLUMNS = ["team_id", "name"]

# Estados já observados nos dados reais. Outros não são rejeitados, só avisados.
OBSERVED_STATUSES = {"FINISHED", "TIMED"}


@dataclass
class ValidationResult:
    valid: pd.DataFrame
    rejected: pd.DataFrame  # inclui a coluna reject_reason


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


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    teams_result = validate_teams(load_all_teams("PL"))
    matches_result = validate_matches(
        load_all_matches("PL"), set(teams_result.valid["team_id"])
    )

    print(f"Equipas: {len(teams_result.valid)} válidas, {len(teams_result.rejected)} rejeitadas")
    print(f"Jogos:   {len(matches_result.valid)} válidos, {len(matches_result.rejected)} rejeitados")