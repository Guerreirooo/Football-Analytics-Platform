"Vistas SQL e métricas, comparadas com valores calculados manualmente"

import pytest

from sqlalchemy import text
from analytics.statistics import (
    compare_with_api, evolution, home_advantage, home_away, rankings, run_compare, season_table,
)
from tests.factories import EXPECTED_2024, TEAMS

def short(team_id):
    return TEAMS[team_id][1]

def test_season_table_matches_the_hand_computed_standings(db_engine):
    expected = [
        {"team": short(t), "played": p, "won": w, "drawn": d, "lost": l, "goals_for": gf,
         "goals_against": ga, "goal_difference": gd, "points": pts}
        for t, _, p, w, d, l, pts, gf, ga, gd in EXPECTED_2024["TOTAL"]
    ]
    assert season_table(2024).to_dict("records") == expected

@pytest.mark.parametrize("scope", ["TOTAL", "HOME", "AWAY"])
def test_stats_per_scope_match_the_hand_computed_values(db_engine, scope):
    with db_engine.connect() as connection:
        rows = connection.execute(text(
            "SELECT team_id, played, won, drawn, lost, points, goals_for, goals_against, "
            "goal_difference FROM v_team_season_stats WHERE season_id = 100 AND scope = :scope"
        ), {"scope": scope}).all()
    actual = {row[0]: tuple(row[1:]) for row in rows}
    expected = {t: (p, w, d, l, pts, gf, ga, gd)
                for t, _, p, w, d, l, pts, gf, ga, gd in EXPECTED_2024[scope]}
    assert actual == expected

def test_home_and_away_performance(db_engine):
    df = home_away(2024)
    alpha = df.set_index("team").loc["Alpha"]
    assert (alpha["home_played"], alpha["away_played"]) == (2, 1)
    assert (float(alpha["home_ppg"]), float(alpha["away_ppg"]), float(alpha["ppg_gap"])) == (2.0, 3.0, -1.0)
    assert df.iloc[0]["team"] == "Delta"

def test_home_advantage_per_season(db_engine):
    df = home_advantage().set_index("season")
    assert df.loc[2024, "matches"] == 6
    assert float(df.loc[2024, "home_win_pct"]) == 33.3
    assert float(df.loc[2024, "avg_home_goals"]) == 1.17
    assert float(df.loc[2024, "avg_away_goals"]) == 1.0
    assert df.loc[2025, "matches"] == 1

def test_rank_gives_ties_the_same_position_and_skips_the_next(db_engine):
    df = rankings(2024).set_index("team")
    assert df["attack_rank"].to_dict() == {"Delta": 1, "Alpha": 2, "Charlie": 3, "Bravo": 4}
    assert df["defense_rank"].to_dict() == {"Alpha": 1, "Charlie": 1, "Delta": 3, "Bravo": 4}
    assert df["table_rank"].to_dict() == {"Alpha": 1, "Charlie": 2, "Delta": 3, "Bravo": 4}

def test_evolution_tracks_the_leader_matchday_by_matchday(db_engine):
    evo = evolution(2024)
    leaders = evo[evo["pos"] == 1].sort_values("matchday")
    assert list(zip(leaders["matchday"], leaders["team"])) == [(1, "Alpha"), (2, "Delta"), (3, "Alpha")]
    final = evo[evo["matchday"] == 3].set_index("team")["points"].to_dict()
    assert final == {"Alpha": 7, "Charlie": 5, "Delta": 4, "Bravo": 0}

def test_reconciliation_with_the_api_passes_for_matching_data(db_engine):
    stats_diff, position_diff = compare_with_api()
    assert stats_diff.empty and position_diff.empty
    assert run_compare("PL") == 0

def test_reconciliation_detects_a_wrong_api_value(db_engine):
    with db_engine.begin() as connection:
        connection.execute(text(
            "UPDATE api_standings SET points = points + 3 "
            "WHERE season_id = 100 AND type = 'TOTAL' AND team_id = 1"
        ))
    stats_diff, _ = compare_with_api()
    assert len(stats_diff) == 1
    row = stats_diff.iloc[0]
    assert (row["team"], row["scope"], row["api_points"], row["calc_points"]) == ("Alpha", "TOTAL", 10, 7)
    assert run_compare("PL") == 1

def test_open_seasons_are_not_reconciled(db_engine):
    with db_engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO api_standings (season_id, type, team_id, stage, position, played_games, "
            "won, draw, lost, points, goals_for, goals_against, goal_difference) "
            "VALUES (200, 'TOTAL', 2, 'REGULAR_SEASON', 1, 99, 99, 0, 0, 297, 99, 0, 99)"
        ))
    stats_diff, position_diff = compare_with_api()
    assert stats_diff.empty and position_diff.empty 
    assert run_compare("PL") == 0