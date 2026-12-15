from dashboard import data
from tests.api_responses import EVOLUTION, standings_response, team_statistics_response

def test_season_label():
    assert data.season_label(2024) == "2024/25"
    assert data.season_label(2099) == "2099/00"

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

def test_goals_chart_data_is_long_form():
    chart = data.goals_chart_data(standings_response("TOTAL"))
    assert len(chart) == 8 and set(chart["Tipo"]) == {"Marcados", "Sofridos"}
    alpha = chart[chart["Equipa"] == "Alpha"].set_index("Tipo")["Golos"]
    assert (alpha["Marcados"], alpha["Sofridos"]) == (4, 1)

def test_home_away_table_orders_by_home_advantage():
    table = data.home_away_table(standings_response("HOME"), standings_response("AWAY"))
    alpha = table.set_index("Equipa").loc["Alpha"]
    assert (alpha["Casa"], alpha["Fora"], alpha["Diferença"]) == (2.0, 3.0, -1.0)
    assert table.iloc[0]["Equipa"] == "Delta"

def test_home_away_table_is_empty_when_a_scope_has_no_games():
    assert data.home_away_table({"table": []}, standings_response("AWAY")).empty

def test_comparison_table_formats_every_value_as_text():
    table = data.comparison_table(team_statistics_response(1), team_statistics_response(2))
    assert list(table.columns) == ["Alpha", "Bravo"]
    assert table.loc["Pontos", "Alpha"] == "7"
    assert table.loc["Pontos por jogo", "Alpha"] == "2.33"
    assert table.loc["Posição", "Bravo"] == "4"

def test_comparison_table_marks_a_missing_scope():
    stats = team_statistics_response(1)
    stats["home"] = None
    table = data.comparison_table(stats, team_statistics_response(2))
    assert table.loc["Pontos por jogo (casa)", "Alpha"] == "—"

def test_comparison_chart_data_has_three_metrics_per_team():
    chart = data.comparison_chart_data(team_statistics_response(1), team_statistics_response(2))
    assert len(chart) == 6 and set(chart["Métrica"]) == {"Pontos", "Golos marcados", "Golos sofridos"}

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