import html

from dashboard import data

def _esc(value) -> str:
    return html.escape(str(value), quote=True)

def _crest(url, size: int = 20) -> str:
    if isinstance(url, str) and url.startswith(("https://", "http://")):
        return f'<img src="{_esc(url)}" alt="" loading="lazy" width="{size}" height="{size}">'
    return '<span class="no-crest"></span>'

def standings_html(standings: dict, scope_label: str, show_zones: bool = True) -> str:
    rows = standings["table"]
    if not rows:
        return ""
    total = len(rows)
    max_points = max(row["points"] for row in rows) or 1

    body = []
    for row in rows:
        zone = data.zone_class(row["position"], total) if show_zones else ""
        name = row["short_name"] or row["team"]
        width = round(100 * row["points"] / max_points)
        body.append(
            f'<tr class="{zone}">'
            f'<td class="pos">{row["position"]}</td>'
            f'<td class="team">{_crest(row.get("crest_url"))}{_esc(name)}</td>'
            f'<td>{row["played"]}</td>'
            f'<td class="hide-sm">{row["won"]}</td>'
            f'<td class="hide-sm">{row["drawn"]}</td>'
            f'<td class="hide-sm">{row["lost"]}</td>'
            f'<td>{row["goals_for"]}</td>'
            f'<td>{row["goals_against"]}</td>'
            f'<td>{data.signed(row["goal_difference"])}</td>'
            f'<td class="pts"><span class="bar" style="width:{width}%"></span>{row["points"]}</td>'
            f'</tr>'
        )

    head = (
        '<tr><th>#</th><th class="team">Equipa</th><th title="Jogos">J</th>'
        '<th class="hide-sm" title="Vitórias">V</th><th class="hide-sm" title="Empates">E</th>'
        '<th class="hide-sm" title="Derrotas">D</th><th title="Golos marcados">GM</th>'
        '<th title="Golos sofridos">GS</th><th title="Diferença de golos">DG</th>'
        '<th title="Pontos">Pts</th></tr>'
    )
    return (
        f'<div class="lt-wrap"><table class="lt"><caption>Classificação: {_esc(scope_label)}</caption>'
        f'<thead>{head}</thead><tbody>{"".join(body)}</tbody></table></div>'
    )

def league_split_html(summary: dict | None) -> str:
    if not summary:
        return ""
    total = summary["matches"]
    parts = [
        ("sp-h", "Vitória da casa", summary["home_wins"]),
        ("sp-d", "Empate", summary["draws"]),
        ("sp-a", "Vitória da visitante", summary["away_wins"]),
    ]
    bar = "".join(
        f'<span class="{cls}" style="width:{100 * n / total:.2f}%" title="{label}: {n}"></span>'
        for cls, label, n in parts
    )
    legend = "".join(
        f'<span><i class="{cls}"></i>{label} {round(100 * n / total)}%</span>' for cls, label, n in parts
    )
    return f'<div class="split">{bar}</div><div class="split-legend">{legend}</div>'

def team_header_html(stats: dict) -> str:
    return (
        f'<div class="team-head">{_crest(stats["team"].get("crest_url"), 44)}'
        f'<span class="name">{_esc(data.team_name(stats))}</span></div>'
    )

def _home_ppg(stats: dict):
    return stats["home"]["points_per_game"] if stats["home"] else None

def _away_ppg(stats: dict):
    return stats["away"]["points_per_game"] if stats["away"] else None

COMPARISON_ROWS = [
    ("Posição", lambda s: s["position"], "low"),
    ("Pontos", lambda s: s["total"]["points"], "high"),
    ("Pontos por jogo", lambda s: s["total"]["points_per_game"], "high"),
    ("Vitórias", lambda s: s["total"]["won"], "high"),
    ("Empates", lambda s: s["total"]["drawn"], None),
    ("Derrotas", lambda s: s["total"]["lost"], "low"),
    ("Golos marcados", lambda s: s["total"]["goals_for"], "high"),
    ("Golos sofridos", lambda s: s["total"]["goals_against"], "low"),
    ("Diferença de golos", lambda s: s["total"]["goal_difference"], "high"),
    ("Pontos por jogo em casa", _home_ppg, "high"),
    ("Pontos por jogo fora", _away_ppg, "high"),
]

def _best(a, b, direction):
    if direction is None or a is None or b is None or a == b:
        return None
    return "a" if (a > b) == (direction == "high") else "b"

def _team_cell(stats: dict) -> str:
    return f'{_crest(stats["team"].get("crest_url"), 28)}{_esc(data.team_name(stats))}'

def comparison_html(stats_a: dict, stats_b: dict) -> str:
    rows = []
    for label, getter, direction in COMPARISON_ROWS:
        a, b = getter(stats_a), getter(stats_b)
        best = _best(a, b, direction)
        class_a = ' class="best"' if best == "a" else ""
        class_b = ' class="best"' if best == "b" else ""
        rows.append(
            f'<tr><td{class_a}>{data.display_value(a)}</td><td class="label">{label}</td>'
            f'<td{class_b}>{data.display_value(b)}</td></tr>'
        )
    head = (
        f'<tr><th scope="col">{_team_cell(stats_a)}</th><th></th>'
        f'<th scope="col">{_team_cell(stats_b)}</th></tr>'
    )
    return f'<table class="vs"><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table>'