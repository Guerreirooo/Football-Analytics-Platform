from dashboard import components, data
from tests.api_responses import standings_response, team_statistics_response

def twenty_teams() -> dict:
    base = standings_response("TOTAL")["table"]
    table = [{**base[i % 4], "position": i + 1, "team_id": i, "short_name": f"T{i + 1}"} for i in range(20)]
    return {"table": table}

def test_the_leader_and_the_last_three_are_marked():
    result = components.standings_html(twenty_teams(), "Total", show_zones=True)
    assert result.count("zone-leader") == 1 and result.count("zone-bottom") == 3

def test_scopes_other_than_total_have_no_zones():
    assert "zone-" not in components.standings_html(twenty_teams(), "Casa", show_zones=False)

def test_names_are_escaped_and_only_http_crests_are_used():
    response = standings_response("TOTAL")
    response["table"][0]["short_name"] = "<script>alert(1)</script>"
    response["table"][0]["crest_url"] = "javascript:alert(1)"
    response["table"][1]["crest_url"] = "https://crests.example.test/3.png"
    result = components.standings_html(response, "Total", show_zones=True)
    assert "<script>" not in result and "&lt;script&gt;" in result
    assert "javascript:" not in result
    assert 'src="https://crests.example.test/3.png"' in result

def test_points_bar_is_proportional_to_the_leader_and_goal_difference_has_signs():
    result = components.standings_html(standings_response("TOTAL"), "Total", show_zones=False)
    assert 'style="width:100%"' in result and 'style="width:71%"' in result  # 7/7 e 5/7
    assert "+3" in result and "\u22126" in result

def test_league_split_shows_the_three_outcomes():
    result = components.league_split_html(data.league_summary(standings_response("HOME")))
    for text in ("Vitória da casa 33%", "Empate 33%", "Vitória da visitante 33%"):
        assert text in result
    assert components.league_split_html(None) == ""

def test_comparison_highlights_the_better_side_of_each_row():
    result = components.comparison_html(team_statistics_response(1), team_statistics_response(2))
    assert '<td class="best">1</td><td class="label">Posição</td><td>4</td>' in result 
    assert '<td class="best">1</td><td class="label">Golos sofridos</td><td>7</td>' in result
    assert '<td class="best">7</td><td class="label">Pontos</td><td>0</td>' in result
    assert '<td>1</td><td class="label">Empates</td><td>0</td>' in result 

def test_comparison_does_not_highlight_ties_or_missing_values():
    a, b = team_statistics_response(1), team_statistics_response(1)
    b["team"] = {**b["team"], "short_name": "Outra"}
    assert "best" not in components.comparison_html(a, b)
    a["home"] = None
    assert "—" in components.comparison_html(a, team_statistics_response(2))