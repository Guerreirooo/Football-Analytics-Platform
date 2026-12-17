import pytest

pytest.importorskip("altair")

from dashboard import charts, data
from tests.api_responses import EVOLUTION, standings_response

def test_race_chart_draws_stripes_lines_dots_and_names():
    frame = data.evolution_frame(EVOLUTION)
    assert len(charts.race_chart(frame, ["Alpha", "Delta"]).to_dict()["layer"]) == 4

def test_race_chart_can_show_the_other_teams_in_the_background():
    frame = data.evolution_frame(EVOLUTION)
    assert len(charts.race_chart(frame, ["Alpha"], show_context=True).to_dict()["layer"]) == 5

def test_race_chart_without_highlighted_teams_keeps_only_the_stripes():
    frame = data.evolution_frame(EVOLUTION)
    assert len(charts.race_chart(frame, []).to_dict()["layer"]) == 1

def test_each_layer_keeps_its_own_color_scale():
    frame = data.evolution_frame(EVOLUTION)
    spec = charts.race_chart(frame, ["Alpha"]).to_dict()
    assert spec["resolve"]["scale"]["color"] == "independent"

def test_home_away_chart_links_the_two_points_of_each_team():
    table = data.home_away_table(standings_response("HOME"), standings_response("AWAY"))
    assert len(charts.home_away_chart(table).to_dict()["layer"]) == 2

def test_attack_defense_chart_has_averages_points_and_labels():
    table = data.standings_table(standings_response("TOTAL"))
    assert len(charts.attack_defense_chart(table).to_dict()["layer"]) == 4