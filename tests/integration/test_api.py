import pytest

from fastapi.testclient import TestClient
from api.main import app
from database.connection import get_engine

@pytest.fixture
def client(db_engine):
    return TestClient(app)

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "up"}

def test_competitions_list_seasons_newest_first(client):
    competitions = client.get("/competitions").json()
    assert [c["code"] for c in competitions] == ["PL"]
    seasons = [(s["start_year"], s["is_closed"], s["matches_finished"], s["matches_total"])
               for s in competitions[0]["seasons"]]
    assert seasons == [(2025, False, 1, 2), (2024, True, 6, 6)]

def test_standings_of_a_closed_season(client):
    body = client.get("/standings", params={"season": 2024}).json()
    assert body["is_season_closed"] is True
    assert [(r["short_name"], r["points"]) for r in body["table"]] == [
        ("Alpha", 7), ("Charlie", 5), ("Delta", 4), ("Bravo", 0)]

@pytest.mark.parametrize("scope, leader, points", [("HOME", "Alpha", 4), ("AWAY", "Charlie", 4)])
def test_standings_by_scope(client, scope, leader, points):
    table = client.get("/standings", params={"season": 2024, "scope": scope}).json()["table"]
    assert (table[0]["short_name"], table[0]["points"]) == (leader, points)

def test_default_season_is_the_most_recent(client):
    body = client.get("/standings").json()
    assert body["season"] == 2025 and body["is_season_closed"] is False
    assert [r["short_name"] for r in body["table"]] == ["Bravo", "Alpha"]

def test_matches_are_paginated_in_chronological_order(client):
    first = client.get("/matches", params={"season": 2024, "limit": 2, "offset": 0}).json()
    second = client.get("/matches", params={"season": 2024, "limit": 2, "offset": 2}).json()
    assert first["total"] == 6
    assert [m["match_id"] for m in first["items"] + second["items"]] == [1001, 1002, 1003, 1004]

def test_matches_beyond_the_end_are_an_empty_page(client):
    body = client.get("/matches", params={"season": 2024, "offset": 100}).json()
    assert body["items"] == [] and body["total"] == 6

def test_matches_filters(client):
    by_team = client.get("/matches", params={"season": 2024, "team_id": 1}).json()
    assert [m["match_id"] for m in by_team["items"]] == [1001, 1003, 1006]
    by_matchday = client.get("/matches", params={"season": 2024, "matchday": 2}).json()
    assert [m["match_id"] for m in by_matchday["items"]] == [1003, 1004]

def test_unplayed_matches_have_null_scores(client):
    items = client.get("/matches", params={"season": 2025, "status": "TIMED"}).json()["items"]
    assert len(items) == 1
    assert items[0]["home_goals"] is None and items[0]["winner"] is None

def test_teams_are_listed_alphabetically_and_searchable(client):
    names = [t["name"] for t in client.get("/teams", params={"season": 2024}).json()["items"]]
    assert names == ["Alpha FC", "Bravo FC", "Charlie FC", "Delta FC"]
    found = client.get("/teams", params={"season": 2024, "q": "char"}).json()
    assert found["total"] == 1 and found["items"][0]["name"] == "Charlie FC"

def test_team_statistics(client):
    body = client.get("/teams/1/statistics", params={"season": 2024}).json()
    assert body["team"]["name"] == "Alpha FC" and body["position"] == 1
    assert (body["total"]["points"], body["total"]["points_per_game"]) == (7, 2.33)
    assert (body["home"]["points"], body["home"]["points_per_game"]) == (4, 2.0)
    assert (body["away"]["points"], body["away"]["points_per_game"]) == (3, 3.0)

@pytest.mark.parametrize("path, params, status, code", [
    ("/matches", {"limit": 1000}, 422, "validation_error"),
    ("/standings", {"scope": "XX"}, 422, "validation_error"),
    ("/standings", {"competition": "XX"}, 404, "not_found"),
    ("/standings", {"season": 2019}, 404, "not_found"),
    ("/teams/999/statistics", {}, 404, "not_found"),
    ("/standings/evolution", {"season": 2019}, 404, "not_found"),
])

def test_error_responses_share_one_format(client, path, params, status, code):
    response = client.get(path, params=params)
    assert response.status_code == status
    assert response.json()["error"]["code"] == code

def test_unknown_season_lists_the_available_ones(client):
    message = client.get("/standings", params={"season": 2019}).json()["error"]["message"]
    assert "Disponíveis: 2025, 2024" in message

def test_team_without_finished_matches_in_a_season_is_a_404(client):
    response = client.get("/teams/3/statistics", params={"season": 2025})
    assert response.status_code == 404
    assert "não tem jogos terminados em PL 2025" in response.json()["error"]["message"]

def test_database_down_returns_503(client, monkeypatch):
    monkeypatch.setenv("POSTGRES_HOST", "127.0.0.1")
    monkeypatch.setenv("POSTGRES_PORT", "1")  # nada à escuta
    get_engine.cache_clear()
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"

def test_evolution_follows_the_leader_matchday_by_matchday(client):
    body = client.get("/standings/evolution", params={"season": 2024}).json()
    assert body["is_season_closed"] is True and len(body["items"]) == 12
    leaders = sorted((i["matchday"], i["team"]) for i in body["items"] if i["position"] == 1)
    assert leaders == [(1, "Alpha"), (2, "Delta"), (3, "Alpha")]
    final = {i["team"]: i["points"] for i in body["items"] if i["matchday"] == 3}
    assert final == {"Alpha": 7, "Charlie": 5, "Delta": 4, "Bravo": 0}