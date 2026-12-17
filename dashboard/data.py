"Respostas da API."

import pandas as pd

SCOPE_LABELS = {"TOTAL": "Total", "HOME": "Casa", "AWAY": "Fora"}

STANDING_COLUMNS = {
    "position": "Pos", "short_name": "Equipa", "played": "J", "won": "V", "drawn": "E",
    "lost": "D", "goals_for": "GM", "goals_against": "GS", "goal_difference": "DG",
    "points": "Pts",
}

EVOLUTION_COLUMNS = {
    "matchday": "Jornada", "team": "Equipa", "points": "Pontos",
    "goal_difference": "DG", "position": "Posição",
}

def season_label(start_year: int) -> str:
    return f"{start_year}/{str(start_year + 1)[-2:]}"

def pt_number(value: float, decimals: int = 2) -> str:
    return f"{value:.{decimals}f}".replace(".", ",")

def display_value(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return pt_number(value)
    return str(value)

def signed(value: int) -> str:
    if value == 0:
        return "0"
    return f"{value:+d}".replace("-", "\u2212")

def _count(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"

def standings_table(standings: dict) -> pd.DataFrame:
    df = pd.DataFrame(standings["table"])
    if df.empty:
        return pd.DataFrame(columns=list(STANDING_COLUMNS.values()))
    df["short_name"] = df["short_name"].fillna(df["team"])
    return df[list(STANDING_COLUMNS)].rename(columns=STANDING_COLUMNS)

def team_options(standings: dict) -> dict[int, str]:
    return {row["team_id"]: row["short_name"] or row["team"] for row in standings["table"]}

def zone_class(position: int, total_teams: int) -> str:
    if position == 1:
        return "zone-leader"
    if total_teams >= 16 and position > total_teams - 3:
        return "zone-bottom"
    return ""

def league_summary(home: dict) -> dict | None:
    table = standings_table(home)
    if table.empty:
        return None
    matches = int(table["J"].sum())
    if matches == 0:
        return None
    return {
        "matches": matches,
        "home_wins": int(table["V"].sum()),
        "draws": int(table["E"].sum()),
        "away_wins": int(table["D"].sum()),
        "home_goals": float(table["GM"].sum()) / matches,
        "away_goals": float(table["GS"].sum()) / matches,
    }

def home_away_table(home: dict, away: dict) -> pd.DataFrame:
    columns = ["Equipa", "Casa", "Fora", "Diferença"]
    home_table, away_table = standings_table(home), standings_table(away)
    if home_table.empty or away_table.empty:
        return pd.DataFrame(columns=columns)

    def points_per_game(table: pd.DataFrame) -> pd.Series:
        indexed = table.set_index("Equipa")
        return (indexed["Pts"] / indexed["J"]).round(2)

    df = pd.DataFrame({"Casa": points_per_game(home_table), "Fora": points_per_game(away_table)})
    df = df.dropna()
    df["Diferença"] = (df["Casa"] - df["Fora"]).round(2)
    df = df.sort_values("Diferença", ascending=False)
    df.index.name = "Equipa"
    return df.reset_index()

def team_name(stats: dict) -> str:
    team = stats["team"]
    return team["short_name"] or team["name"]

def team_sentence(stats: dict) -> str:
    total = stats["total"]
    position = f"{stats['position']}.º lugar" if stats["position"] else "Sem posição"
    return (
        f"{position} com {_count(total['points'], 'ponto', 'pontos')} "
        f"({pt_number(total['points_per_game'])} por jogo), "
        f"{_count(total['goals_for'], 'golo marcado', 'golos marcados')} e "
        f"{_count(total['goals_against'], 'golo sofrido', 'golos sofridos')}."
    )

def team_scopes_table(stats: dict) -> pd.DataFrame:
    rows = []
    for label, key in (("Total", "total"), ("Casa", "home"), ("Fora", "away")):
        scope = stats[key]
        if scope is None:
            continue
        rows.append({
            "Âmbito": label, "J": scope["played"], "V": scope["won"], "E": scope["drawn"],
            "D": scope["lost"], "GM": scope["goals_for"], "GS": scope["goals_against"],
            "DG": scope["goal_difference"], "Pts": scope["points"], "PPJ": scope["points_per_game"],
        })
    return pd.DataFrame(rows)

def evolution_frame(evolution: dict) -> pd.DataFrame:
    df = pd.DataFrame(evolution["items"])
    if df.empty:
        return pd.DataFrame(columns=list(EVOLUTION_COLUMNS.values()))
    return df[list(EVOLUTION_COLUMNS)].rename(columns=EVOLUTION_COLUMNS)

def top_teams(frame: pd.DataFrame, n: int = 5) -> list[str]:
    if frame.empty:
        return []
    last = frame[frame["Jornada"] == frame["Jornada"].max()].sort_values("Posição")
    return list(last["Equipa"].head(n))

def race_headline(frame: pd.DataFrame, is_closed: bool) -> str:
    if frame.empty:
        return "Ainda não há jornadas terminadas."
    leaders = (
        frame[frame["Posição"] == 1]
        .sort_values(["Jornada", "Pontos"], ascending=[True, False])
        .drop_duplicates("Jornada")
        .set_index("Jornada")["Equipa"]
    )
    last = int(frame["Jornada"].max())
    team = leaders.loc[last]
    since = last
    while (since - 1) in leaders.index and leaders.loc[since - 1] == team:
        since -= 1
    points = int(frame[(frame["Jornada"] == last) & (frame["Equipa"] == team)]["Pontos"].iloc[0])
    start = "desde a primeira jornada" if since == 1 else f"desde a jornada {since}"
    if is_closed:
        return f"{team} terminou em 1.º com {_count(points, 'ponto', 'pontos')} e liderou {start}."
    rounds = _count(last, "jornada", "jornadas")
    return f"{team} lidera com {_count(points, 'ponto', 'pontos')} após {rounds}, {start}."