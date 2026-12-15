from tests.factories import EXPECTED_2024, TEAMS

NOTE = "Classificação calculada a partir dos jogos terminados, sem deduções de pontos."

COMPETITIONS = [{
    "code": "PL", "name": "Premier League", "type": "LEAGUE",
    "seasons": [{"start_year": 2024, "start_date": "2024-08-16", "end_date": "2025-05-25",
                 "matches_finished": 6, "matches_total": 6, "is_closed": True}],
}]

EVOLUTION = {
    "competition": "PL", "season": 2024, "is_season_closed": True, "note": NOTE,
    "items": [
        {"matchday": 1, "team": "Alpha", "points": 3, "goal_difference": 2, "position": 1},
        {"matchday": 1, "team": "Charlie", "points": 1, "goal_difference": 0, "position": 2},
        {"matchday": 1, "team": "Delta", "points": 1, "goal_difference": 0, "position": 2},
        {"matchday": 1, "team": "Bravo", "points": 0, "goal_difference": -2, "position": 4},
        {"matchday": 2, "team": "Delta", "points": 4, "goal_difference": 2, "position": 1},
        {"matchday": 2, "team": "Alpha", "points": 4, "goal_difference": 2, "position": 2},
        {"matchday": 2, "team": "Charlie", "points": 2, "goal_difference": 0, "position": 3},
        {"matchday": 2, "team": "Bravo", "points": 0, "goal_difference": -4, "position": 4},
    ],
}

def standings_response(scope: str) -> dict:
    table = []
    for team_id, position, played, won, draw, lost, points, gf, ga, gd in EXPECTED_2024[scope]:
        name, short_name, tla = TEAMS[team_id]
        table.append({
            "position": position, "team_id": team_id, "team": name, "short_name": short_name,
            "tla": tla, "crest_url": None, "played": played, "won": won, "drawn": draw,
            "lost": lost, "goals_for": gf, "goals_against": ga, "goal_difference": gd,
            "points": points,
        })
    return {"competition": "PL", "season": 2024, "scope": scope, "is_season_closed": True,
            "note": NOTE, "table": table}

def scope_stats(scope: str, team_id: int) -> dict | None:
    for t, _, played, won, draw, lost, points, gf, ga, gd in EXPECTED_2024[scope]:
        if t == team_id:
            return {"played": played, "won": won, "drawn": draw, "lost": lost, "goals_for": gf,
                    "goals_against": ga, "goal_difference": gd, "points": points,
                    "points_per_game": round(points / played, 2)}
    return None

def team_statistics_response(team_id: int) -> dict:
    name, short_name, tla = TEAMS[team_id]
    position = next(pos for t, pos, *_ in EXPECTED_2024["TOTAL"] if t == team_id)
    return {
        "team": {"team_id": team_id, "name": name, "short_name": short_name, "tla": tla,
                 "crest_url": None},
        "competition": "PL", "season": 2024, "position": position,
        "total": scope_stats("TOTAL", team_id),
        "home": scope_stats("HOME", team_id),
        "away": scope_stats("AWAY", team_id),
    }