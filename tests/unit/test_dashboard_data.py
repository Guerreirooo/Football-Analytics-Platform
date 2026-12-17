import pandas as pd

from dashboard import data
from tests.api_responses import EVOLUTION, standings_response, team_statistics_response

def test_season_label():
    assert data.season_label(2024) == "2024/25"
    assert data.season_label(2099) == "2099/00"

def test_numbers_use_the_portuguese_format():
    assert data.pt_number(2.333) == "2,33"
    assert (data.display_value(None), data.display_value(7), data.display_value(1.5)) == ("—", "7", "1,50")
    assert (data.signed(0), data.signed(5), data.signed(-6)) == ("0", "+5", "\u22126")

def test_standings_table_has_short_headers_in_table_order():
    table = data.standings_table(standings_response("TOTAL"))
    assert list(table.columns) == ["Pos", "Equipa", "J", "V", "E", "D", "GM", "GS", "DG", "Pts"]
    assert list(table["Equipa"]) == ["Alpha", "Charlie", "Delta", "Bravo"]
    assert list(table["Pts"]) == [7, 5, 4, 0]

def test_standings_table_of_an_empty_season_keeps_the_columns():
    table = data.standings_table({"table": []})
    assert table.empty and "Pts" in table.columns

def test_team_options_follow_the_table_order_and_fall_back_to_the_full_name():
    assert list(data.team_options(standings_response("TOTAL")).items()) == [
        (1, "Alpha"), (3, "Charlie"), (4, "Delta"), (2, "Bravo")]
    assert data.team_options({"table": [{"team_id": 9, "team": "Full Name FC", "short_name": None}]}) == {
        9: "Full Name FC"}

def test_zone_class_marks_the_leader_and_the_last_three_of_a_big_league():
    assert data.zone_class(1, 20) == "zone-leader"
    assert [data.zone_class(p, 20) for p in (4, 17, 18, 19, 20)] == ["", "", "zone-bottom", "zone-bottom", "zone-bottom"]
    assert data.zone_class(4, 4) == ""

def test_league_summary_comes_from_the_home_standings():
    summary = data.league_summary(standings_response("HOME"))
    assert summary["matches"] == 6
    assert (summary["home_wins"], summary["draws"], summary["away_wins"]) == (2, 2, 2)
    assert round(summary["home_goals"], 2) == 1.17 and summary["away_goals"] == 1.0
    assert data.league_summary({"table": []}) is None

def test_home_away_table_orders_by_home_advantage():
    table = data.home_away_table(standings_response("HOME"), standings_response("AWAY"))
    alpha = table.set_index("Equipa").loc["Alpha"]
    assert (alpha["Casa"], alpha["Fora"], alpha["Diferença"]) == (2.0, 3.0, -1.0)
    assert table.iloc[0]["Equipa"] == "Delta"

def test_home_away_table_is_empty_when_a_scope_has_no_games():
    assert data.home_away_table({"table": []}, standings_response("AWAY")).empty

def test_team_sentence_handles_singular_and_plural():
    assert data.team_sentence(team_statistics_response(1)) == ("1.º lugar com 7 pontos (2,33 por jogo), 4 golos marcados e 1 golo sofrido.")

def test_team_scopes_table_skips_a_missing_scope():
    stats = team_statistics_response(1)
    assert list(data.team_scopes_table(stats)["Âmbito"]) == ["Total", "Casa", "Fora"]
    stats["away"] = None
    assert list(data.team_scopes_table(stats)["Âmbito"]) == ["Total", "Casa"]

def test_evolution_frame_and_top_teams():
    frame = data.evolution_frame(EVOLUTION)
    assert list(frame.columns) == ["Jornada", "Equipa", "Pontos", "DG", "Posição"]
    assert data.top_teams(frame, 2) == ["Delta", "Alpha"]
    assert data.top_teams(data.evolution_frame({"items": []})) == []

def test_race_headline_for_a_closed_and_an_open_season():
    frame = data.evolution_frame(EVOLUTION)
    assert data.race_headline(frame, True) == "Delta terminou em 1.º com 4 pontos e liderou desde a jornada 2."
    assert data.race_headline(frame, False) == "Delta lidera com 4 pontos após 2 jornadas, desde a jornada 2."

def test_race_headline_counts_the_whole_streak():
    frame = pd.DataFrame({
        "Jornada": [1, 2, 3, 1, 2, 3], "Equipa": ["A", "A", "A", "B", "B", "B"],
        "Pontos": [3, 6, 9, 0, 0, 3], "Posição": [1, 1, 1, 2, 2, 2],
    })
    assert data.race_headline(frame, True) == "A terminou em 1.º com 9 pontos e liderou desde a primeira jornada."

def test_race_headline_without_matchdays():
    assert "Ainda não" in data.race_headline(data.evolution_frame({"items": []}), True)