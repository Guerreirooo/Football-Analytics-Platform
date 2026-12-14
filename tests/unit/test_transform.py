import json
import sys
import pandas as pd
import pytest

from processing import transform
from processing.transform import (
    latest_snapshot, matches_to_dataframe, standings_to_dataframe, teams_to_dataframe,
)

from tests.factories import (
    EXPECTED_2024, MATCHES_2024, SEASON_2024, TEAMS, make_api_standings, make_match, make_team,
)

def test_matches_keep_only_whitelisted_columns():
    df = matches_to_dataframe({"matches": MATCHES_2024})
    assert set(df.columns) == {
        "match_id", "season_id", "utc_date", "status", "matchday", "stage",
        "home_team_id", "away_team_id", "winner", "duration", "home_goals", "away_goals",
        "home_goals_ht", "away_goals_ht", "last_updated", "season_year",
    }
    assert len(df) == 6

def test_matches_have_the_expected_types():
    df = matches_to_dataframe({"matches": MATCHES_2024})
    assert str(df["home_goals"].dtype) == "Int64"
    assert str(df["utc_date"].dt.tz) == "UTC"
    assert (df["season_year"] == 2024).all()

def test_unplayed_matches_keep_missing_scores():
    unplayed = make_match(9, 1, 1, 2, utc_date="2026-01-01T12:00:00Z", **SEASON_2024)
    df = matches_to_dataframe({"matches": [MATCHES_2024[0], unplayed]})
    assert str(df["home_goals"].dtype) == "Int64"
    assert df.loc[0, "home_goals"] == 2
    assert pd.isna(df.loc[1, "home_goals"]) and pd.isna(df.loc[1, "winner"])
    assert df.loc[1, "status"] == "TIMED"

def test_teams_keep_only_club_data():
    df = teams_to_dataframe({"teams": [make_team(1, *TEAMS[1])]})
    assert list(df.columns) == [
        "team_id", "name", "short_name", "tla", "crest_url", "address",
        "website", "founded", "club_colors", "venue",
    ]
    assert df.loc[0, "name"] == "Alpha FC"
    assert str(df["founded"].dtype) == "Int64"

def test_standings_have_one_row_per_team_and_scope():
    df = standings_to_dataframe(make_api_standings(100, EXPECTED_2024))
    assert len(df) == 12
    assert set(df["type"]) == {"TOTAL", "HOME", "AWAY"}
    assert (df["season_id"] == 100).all()
    alpha = df[(df["type"] == "TOTAL") & (df["team_id"] == 1)].iloc[0]
    assert (alpha["points"], alpha["goals_for"], alpha["position"]) == (7, 4, 1)
    assert alpha["form"] == "W,D,W"

def test_blank_form_becomes_missing():
    df = standings_to_dataframe(make_api_standings(100, EXPECTED_2024))
    assert df[df["type"] == "HOME"]["form"].isna().all()

def test_latest_snapshot_picks_the_newest_timestamp(tmp_path):
    for name in ("matches_20261130T154631Z.json", "matches_20261206T192151Z.json",
                 "teams_20261211T000000Z.json"):
        (tmp_path / name).write_text("{}")
    assert latest_snapshot(tmp_path, "matches").name == "matches_20261206T192151Z.json"

def test_latest_snapshot_without_files_fails(tmp_path):
    with pytest.raises(FileNotFoundError):
        latest_snapshot(tmp_path, "matches")

def _dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")

def test_transform_step_writes_all_tables(tmp_path, monkeypatch):
    raw_dir, processed_dir = tmp_path / "raw", tmp_path / "processed"
    monkeypatch.setattr(transform, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(transform, "RAW_DIR", raw_dir)
    monkeypatch.setattr(transform, "PROCESSED_DIR", processed_dir)
    monkeypatch.setattr(sys, "argv", ["transform"])

    ts = "20260101T000000Z"
    _dump(raw_dir / "PL" / f"competition_{ts}.json",
          {"id": 2021, "code": "PL", "name": "Premier League", "type": "LEAGUE"})
    _dump(raw_dir / "PL" / "2024" / f"teams_{ts}.json",
          {"teams": [make_team(t, *TEAMS[t]) for t in TEAMS]})
    _dump(raw_dir / "PL" / "2024" / f"matches_{ts}.json", {"matches": MATCHES_2024})
    _dump(raw_dir / "PL" / "2024" / f"standings_{ts}.json", make_api_standings(100, EXPECTED_2024))

    assert transform.main() == 0

    out = processed_dir / "PL"
    sizes = {name: len(pd.read_parquet(out / f"{name}.parquet"))
             for name in ("competitions", "seasons", "teams", "matches", "standings")}
    assert sizes == {"competitions": 1, "seasons": 1, "teams": 4, "matches": 6, "standings": 12}
    assert str(pd.read_parquet(out / "matches.parquet")["home_goals"].dtype) == "Int64"