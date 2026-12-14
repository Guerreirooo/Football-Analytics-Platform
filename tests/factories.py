TEAMS = {
    1: ("Alpha FC", "Alpha", "ALP"),
    2: ("Bravo FC", "Bravo", "BRA"),
    3: ("Charlie FC", "Charlie", "CHA"),
    4: ("Delta FC", "Delta", "DEL"),
}

SEASON_2024 = {"season_id": 100, "season_start": "2024-08-16", "season_end": "2025-05-25"}
SEASON_2025 = {"season_id": 200, "season_start": "2025-08-15", "season_end": "2026-05-24"}

def team_ref(team_id: int) -> dict:
    name, short_name, tla = TEAMS[team_id]
    return {"id": team_id, "name": name, "shortName": short_name, "tla": tla,
            "crest": f"https://crests.example.test/{team_id}.png"}

def make_team(team_id: int, name: str, short_name: str, tla: str) -> dict:
    return {
        **team_ref(team_id),
        "area": {"id": 2072, "name": "England", "code": "ENG", "flag": None},
        "address": f"{name} Stadium Road",
        "website": f"http://www.{short_name.lower()}.example.test",
        "founded": 1880 + team_id,
        "clubColors": "Red / White",
        "venue": f"{short_name} Park",
        "runningCompetitions": [],
        "coach": {"id": 1, "name": "Coach"},
        "squad": [],
        "staff": [],
        "lastUpdated": "2022-02-10T19:48:56Z",
    }

def make_match(match_id, matchday, home, away, home_goals=None, away_goals=None, *,
               utc_date, season_id, season_start, season_end) -> dict:
    played = home_goals is not None
    if not played:
        winner = None
    elif home_goals > away_goals:
        winner = "HOME_TEAM"
    elif home_goals < away_goals:
        winner = "AWAY_TEAM"
    else:
        winner = "DRAW"
    return {
        "area": {"id": 2072, "name": "England", "code": "ENG", "flag": None},
        "competition": {"id": 2021, "name": "Premier League", "code": "PL",
                        "type": "LEAGUE", "emblem": None},
        "season": {"id": season_id, "startDate": season_start, "endDate": season_end,
                   "currentMatchday": matchday, "winner": None},
        "id": match_id,
        "utcDate": utc_date,
        "status": "FINISHED" if played else "TIMED",
        "matchday": matchday,
        "stage": "REGULAR_SEASON",
        "group": None,
        "lastUpdated": "2025-06-08T20:20:25Z",
        "homeTeam": team_ref(home),
        "awayTeam": team_ref(away),
        "score": {
            "winner": winner,
            "duration": "REGULAR",
            "fullTime": {"home": home_goals, "away": away_goals},
            "halfTime": {"home": 0 if played else None, "away": 0 if played else None},
        },
        "odds": {"msg": "Activate Odds-Package in User-Panel to retrieve odds."},
        "referees": [],
    }

MATCHES_2024 = [
    make_match(1001, 1, 1, 2, 2, 0, utc_date="2024-08-17T14:00:00Z", **SEASON_2024),  # Alpha 2-0 Bravo
    make_match(1002, 1, 3, 4, 1, 1, utc_date="2024-08-17T16:30:00Z", **SEASON_2024),  # Charlie 1-1 Delta
    make_match(1003, 2, 1, 3, 0, 0, utc_date="2024-08-24T14:00:00Z", **SEASON_2024),  # Alpha 0-0 Charlie
    make_match(1004, 2, 4, 2, 3, 1, utc_date="2024-08-24T16:30:00Z", **SEASON_2024),  # Delta 3-1 Bravo
    make_match(1005, 3, 2, 3, 0, 2, utc_date="2024-08-31T14:00:00Z", **SEASON_2024),  # Bravo 0-2 Charlie
    make_match(1006, 3, 4, 1, 1, 2, utc_date="2024-08-31T16:30:00Z", **SEASON_2024),  # Delta 1-2 Alpha
]

MATCHES_2025 = [
    make_match(2001, 1, 2, 1, 1, 0, utc_date="2025-08-16T14:00:00Z", **SEASON_2025),  # Bravo 1-0 Alpha
    make_match(2002, 2, 3, 4, utc_date="2025-08-23T14:00:00Z", **SEASON_2025),        # por disputar
]

EXPECTED_2024 = {
    "TOTAL": [(1, 1, 3, 2, 1, 0, 7, 4, 1, 3), (3, 2, 3, 1, 2, 0, 5, 3, 1, 2),
              (4, 3, 3, 1, 1, 1, 4, 5, 4, 1), (2, 4, 3, 0, 0, 3, 0, 1, 7, -6)],
    "HOME": [(1, 1, 2, 1, 1, 0, 4, 2, 0, 2), (4, 2, 2, 1, 0, 1, 3, 4, 3, 1),
             (3, 3, 1, 0, 1, 0, 1, 1, 1, 0), (2, 4, 1, 0, 0, 1, 0, 0, 2, -2)],
    "AWAY": [(3, 1, 2, 1, 1, 0, 4, 2, 0, 2), (1, 2, 1, 1, 0, 0, 3, 2, 1, 1),
             (4, 3, 1, 0, 1, 0, 1, 1, 1, 0), (2, 4, 2, 0, 0, 2, 0, 1, 5, -4)],
}

def make_api_standings(season_id: int, expected: dict) -> dict:
    standings = []
    for scope, rows in expected.items():
        table = []
        for team_id, position, played, won, draw, lost, points, gf, ga, gd in rows:
            table.append({
                "position": position,
                "team": team_ref(team_id),
                "playedGames": played,
                "form": "W,D,W" if (scope == "TOTAL" and position == 1) else "",
                "won": won, "draw": draw, "lost": lost, "points": points,
                "goalsFor": gf, "goalsAgainst": ga, "goalDifference": gd,
            })
        standings.append({"stage": "REGULAR_SEASON", "type": scope, "group": None, "table": table})
    return {"season": {"id": season_id, "startDate": "2024-08-16", "endDate": "2025-05-25"},
            "standings": standings}