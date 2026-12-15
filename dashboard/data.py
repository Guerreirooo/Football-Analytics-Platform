"Respostas da API"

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

COMPARISON_LABELS = [
    "Posição", "Pontos", "Pontos por jogo", "Vitórias", "Empates", "Derrotas",
    "Golos marcados", "Golos sofridos", "Diferença de golos",
    "Pontos por jogo (casa)", "Pontos por jogo (fora)",
]

def season_label(start_year: int) -> str:
    return f"{start_year}/{str(start_year + 1)[-2:]}"

def standings_table(standings: dict) -> pd.DataFrame:
    df = pd.DataFrame(standings["table"])
    if df.empty:
        return pd.DataFrame(columns=list(STANDING_COLUMNS.values()))
    df["short_name"] = df["short_name"].fillna(df["team"])
    return df[list(STANDING_COLUMNS)].rename(columns=STANDING_COLUMNS)

def team_options(standings: dict) -> dict[int, str]:
    return {row["team_id"]: row["short_name"] or row["team"] for row in standings["table"]}

def goals_chart_data(standings: dict) -> pd.DataFrame:
    table = standings_table(standings)
    long = table.melt(id_vars="Equipa", value_vars=["GM", "GS"], var_name="Tipo", value_name="Golos")
    long["Tipo"] = long["Tipo"].map({"GM": "Marcados", "GS": "Sofridos"})
    return long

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

def home_away_chart_data(table: pd.DataFrame) -> pd.DataFrame:
    return table.melt(id_vars="Equipa", value_vars=["Casa", "Fora"],
                      var_name="Local", value_name="Pontos por jogo")

def _team_name(stats: dict) -> str:
    team = stats["team"]
    return team["short_name"] or team["name"]

def _format(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)

def comparison_table(stats_a: dict, stats_b: dict) -> pd.DataFrame:
    def column(stats: dict) -> list[str]:
        total, home, away = stats["total"], stats["home"], stats["away"]
        values = [
            stats["position"], total["points"], total["points_per_game"],
            total["won"], total["drawn"], total["lost"],
            total["goals_for"], total["goals_against"], total["goal_difference"],
            home["points_per_game"] if home else None,
            away["points_per_game"] if away else None,
        ]
        return [_format(value) for value in values]

    return pd.DataFrame(
        {_team_name(stats_a): column(stats_a), _team_name(stats_b): column(stats_b)},
        index=COMPARISON_LABELS,
    )

def comparison_chart_data(stats_a: dict, stats_b: dict) -> pd.DataFrame:
    rows = []
    for stats in (stats_a, stats_b):
        total = stats["total"]
        for metric, value in (("Pontos", total["points"]), ("Golos marcados", total["goals_for"]),
                              ("Golos sofridos", total["goals_against"])):
            rows.append({"Métrica": metric, "Equipa": _team_name(stats), "Valor": value})
    return pd.DataFrame(rows)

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