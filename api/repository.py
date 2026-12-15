from dataclasses import dataclass
from sqlalchemy import text
from sqlalchemy.engine import Connection
from analytics.statistics import read_sql_file

@dataclass(frozen=True)
class SeasonRef:
    season_id: int
    start_year: int
    competition_code: str
    is_closed: bool

_SEASON_TEAMS = """
    WITH season_teams AS (
        SELECT home_team_id AS team_id FROM matches WHERE season_id = :season_id
        UNION
        SELECT away_team_id FROM matches WHERE season_id = :season_id
    )
"""

def list_competition_seasons(conn: Connection, code: str) -> list[SeasonRef]:
    rows = conn.execute(
        text("""
            SELECT s.season_id, s.start_year, COALESCE(ss.is_closed, false) AS is_closed
            FROM seasons s
            JOIN competitions c ON c.competition_id = s.competition_id
            LEFT JOIN v_season_status ss ON ss.season_id = s.season_id
            WHERE c.code = :code
            ORDER BY s.start_year DESC
        """),
        {"code": code},
    ).mappings().all()
    return [SeasonRef(r["season_id"], r["start_year"], code, r["is_closed"]) for r in rows]

def list_competitions(conn: Connection) -> list[dict]:
    rows = conn.execute(
        text("""
            SELECT c.code, c.name, c.type,
                   s.start_year, s.start_date, s.end_date,
                   ss.finished, ss.total, ss.is_closed
            FROM competitions c
            LEFT JOIN seasons s ON s.competition_id = c.competition_id
            LEFT JOIN v_season_status ss ON ss.season_id = s.season_id
            ORDER BY c.code, s.start_year DESC
        """)
    ).mappings().all()

    competitions: dict[str, dict] = {}
    for row in rows:
        competition = competitions.setdefault(
            row["code"],
            {"code": row["code"], "name": row["name"], "type": row["type"], "seasons": []},
        )
        if row["start_year"] is not None:
            competition["seasons"].append({
                "start_year": row["start_year"],
                "start_date": row["start_date"],
                "end_date": row["end_date"],
                "matches_finished": row["finished"] or 0,
                "matches_total": row["total"] or 0,
                "is_closed": bool(row["is_closed"]),
            })
    return list(competitions.values())

def list_teams(conn: Connection, season_id: int, q: str | None, limit: int, offset: int):
    where = ""
    params: dict = {"season_id": season_id}
    if q:
        where = "WHERE t.name ILIKE :q OR t.short_name ILIKE :q"
        params["q"] = f"%{q}%"

    total = conn.execute(
        text(f"""{_SEASON_TEAMS}
            SELECT count(*) FROM teams t JOIN season_teams st ON st.team_id = t.team_id {where}"""),
        params,
    ).scalar_one()

    rows = conn.execute(
        text(f"""{_SEASON_TEAMS}
            SELECT t.team_id, t.name, t.short_name, t.tla, t.crest_url,
                   t.venue, t.founded, t.club_colors
            FROM teams t JOIN season_teams st ON st.team_id = t.team_id
            {where}
            ORDER BY t.name
            LIMIT :limit OFFSET :offset"""),
        {**params, "limit": limit, "offset": offset},
    ).mappings().all()
    return total, [dict(r) for r in rows]

def list_matches(
    conn: Connection, season_id: int, team_id: int | None, status: str | None,
    matchday: int | None, limit: int, offset: int,
):
    conditions = ["m.season_id = :season_id"]
    params: dict = {"season_id": season_id}
    if team_id is not None:
        conditions.append("(m.home_team_id = :team_id OR m.away_team_id = :team_id)")
        params["team_id"] = team_id
    if status:
        conditions.append("m.status = :status")
        params["status"] = status.upper()
    if matchday is not None:
        conditions.append("m.matchday = :matchday")
        params["matchday"] = matchday
    where = " AND ".join(conditions)

    total = conn.execute(text(f"SELECT count(*) FROM matches m WHERE {where}"), params).scalar_one()

    rows = conn.execute(
        text(f"""
            SELECT m.match_id, m.matchday, m.utc_date, m.status, m.stage,
                   m.home_team_id, COALESCE(h.short_name, h.name) AS home_team,
                   m.away_team_id, COALESCE(a.short_name, a.name) AS away_team,
                   m.home_goals, m.away_goals, m.home_goals_ht, m.away_goals_ht, m.winner
            FROM matches m
            JOIN teams h ON h.team_id = m.home_team_id
            JOIN teams a ON a.team_id = m.away_team_id
            WHERE {where}
            ORDER BY m.utc_date, m.match_id
            LIMIT :limit OFFSET :offset"""),
        {**params, "limit": limit, "offset": offset},
    ).mappings().all()
    return total, [dict(r) for r in rows]

def get_standings(conn: Connection, season_id: int, scope: str) -> list[dict]:
    rows = conn.execute(
        text("""
            SELECT row_number() OVER (
                       ORDER BY st.points DESC, st.goal_difference DESC, st.goals_for DESC, t.name
                   ) AS position,
                   t.team_id, t.name AS team, t.short_name, t.tla, t.crest_url,
                   st.played, st.won, st.drawn, st.lost,
                   st.goals_for, st.goals_against, st.goal_difference, st.points
            FROM v_team_season_stats st
            JOIN teams t ON t.team_id = st.team_id
            WHERE st.season_id = :season_id AND st.scope = :scope
            ORDER BY position
        """),
        {"season_id": season_id, "scope": scope},
    ).mappings().all()
    return [dict(r) for r in rows]

def get_team(conn: Connection, team_id: int) -> dict | None:
    row = conn.execute(
        text("SELECT team_id, name, short_name, tla, crest_url FROM teams WHERE team_id = :team_id"),
        {"team_id": team_id},
    ).mappings().first()
    return dict(row) if row else None

def get_team_scope_stats(conn: Connection, season_id: int, team_id: int) -> dict[str, dict]:
    rows = conn.execute(
        text("""
            SELECT scope, played, won, drawn, lost,
                   goals_for, goals_against, goal_difference, points
            FROM v_team_season_stats
            WHERE season_id = :season_id AND team_id = :team_id
        """),
        {"season_id": season_id, "team_id": team_id},
    ).mappings().all()
    return {r["scope"]: dict(r) for r in rows}

def get_evolution(conn: Connection, competition_code: str, season_year: int) -> list[dict]:
    rows = conn.execute(
        text(read_sql_file("evolution.sql")),
        {"code": competition_code, "year": season_year},
    ).mappings().all()
    return [
        {"matchday": r["matchday"], "team": r["team"], "points": r["points"],
         "goal_difference": r["goal_difference"], "position": r["pos"]}
        for r in rows
    ]