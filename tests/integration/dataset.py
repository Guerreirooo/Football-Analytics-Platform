import pandas as pd

from datetime import date
from processing.transform import matches_to_dataframe, standings_to_dataframe, teams_to_dataframe
from processing.validation import validate_matches, validate_teams
from tests.factories import (EXPECTED_2024, MATCHES_2024, MATCHES_2025, TEAMS, make_api_standings, make_team,)

def build_tables() -> dict[str, pd.DataFrame]:
    competitions = pd.DataFrame([
        {"competition_id": 2021, "code": "PL", "name": "Premier League", "type": "LEAGUE"},
    ])
    seasons = pd.DataFrame([
        {"season_id": 100, "competition_id": 2021, "start_year": 2024,
         "start_date": date(2024, 8, 16), "end_date": date(2025, 5, 25)},
        {"season_id": 200, "competition_id": 2021, "start_year": 2025,
         "start_date": date(2025, 8, 15), "end_date": date(2026, 5, 24)},
    ])
    teams = validate_teams(teams_to_dataframe({"teams": [make_team(t, *TEAMS[t]) for t in TEAMS]}))
    matches = validate_matches(
        matches_to_dataframe({"matches": MATCHES_2024 + MATCHES_2025}), set(teams.valid["team_id"])
    )
    assert teams.rejected.empty and matches.rejected.empty, "o dataset de teste tem de ser válido"

    return {
        "competitions": competitions,
        "seasons": seasons,
        "teams": teams.valid,
        "matches": matches.valid.drop(columns="season_year"),
        "standings": standings_to_dataframe(make_api_standings(100, EXPECTED_2024)),
    }