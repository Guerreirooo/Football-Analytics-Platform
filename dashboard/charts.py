import altair as alt
import pandas as pd

from dashboard import theme

def _ticks(last: int, step: int = 5) -> list[int]:
    return sorted({1, last, *range(step, last + 1, step)})

def race_chart(frame: pd.DataFrame, highlighted: list[str], show_context: bool = False):
    df = frame.rename(columns={"Jornada": "matchday", "Equipa": "team",
                               "Pontos": "points", "Posição": "position"})
    last = int(df["matchday"].max())
    teams = int(df["team"].nunique())

    x_scale = alt.Scale(domain=[0.5, last + 0.5], nice=False)
    y_scale = alt.Scale(domain=[0.5, teams + 0.5], reverse=True, nice=False)
    x_axis = alt.Axis(title="Jornada", values=_ticks(last), grid=False, domain=False, ticks=False,
                      labelColor=theme.CHALK, titleColor=theme.CHALK, labelPadding=6)
    y_axis = alt.Axis(title="Posição", values=_ticks(teams), grid=True, gridColor=theme.CHALK,
                      gridOpacity=0.1, domain=False, ticks=False, labelColor=theme.CHALK,
                      titleColor=theme.CHALK, labelPadding=8)
    x = alt.X("matchday:Q", scale=x_scale, axis=x_axis)
    y = alt.Y("position:Q", scale=y_scale, axis=y_axis)

    rounds = range(1, last + 1)
    bands = pd.DataFrame({
        "start": [m - 0.5 for m in rounds],
        "end": [m + 0.5 for m in rounds],
        "shade": ["a" if m % 2 else "b" for m in rounds],
    })
    stripes = alt.Chart(bands).mark_rect().encode(
        x=alt.X("start:Q", scale=x_scale, axis=x_axis),
        x2="end:Q",
        color=alt.Color("shade:N", legend=None,
                        scale=alt.Scale(domain=["a", "b"], range=[theme.TURF, theme.TURF_LIGHT])),
    )

    layers = [stripes]
    if show_context:
        layers.append(alt.Chart(df).mark_line(
            color=theme.CHALK, opacity=0.1, strokeWidth=1, interpolate="monotone"
        ).encode(x=x, y=y, detail="team:N"))

    if highlighted:
        palette = alt.Scale(
            domain=highlighted,
            range=[theme.TEAM_COLORS[i % len(theme.TEAM_COLORS)] for i in range(len(highlighted))],
        )
        color = alt.Color("team:N", scale=palette, legend=None)
        selected = df[df["team"].isin(highlighted)]
        ends = selected[selected["matchday"] == last]
        tooltip = [alt.Tooltip("team:N", title="Equipa"), alt.Tooltip("matchday:Q", title="Jornada"),
                   alt.Tooltip("position:Q", title="Posição"), alt.Tooltip("points:Q", title="Pontos")]
        layers.append(alt.Chart(selected).mark_line(
            strokeWidth=3.5, interpolate="monotone", strokeCap="round"
        ).encode(x=x, y=y, color=color, tooltip=tooltip))
        layers.append(alt.Chart(ends).mark_circle(size=100, opacity=1).encode(x=x, y=y, color=color))
        layers.append(alt.Chart(ends).mark_text(align="left", dx=10, fontSize=14, fontWeight=600).encode(
            x=x, y=y, text="team:N", color=color))

    return (
        alt.layer(*layers)
        .resolve_scale(color="independent")
        .properties(height=360, padding={"left": 6, "right": 110, "top": 8, "bottom": 4})
        .configure(background="transparent")
        .configure_view(stroke=None)
    )

def home_away_chart(table: pd.DataFrame):
    df = table.rename(columns={"Equipa": "team", "Casa": "home", "Fora": "away"})[["team", "home", "away"]]
    order = list(df["team"])
    scale = alt.Scale(domain=[0, 3])
    x_axis = alt.Axis(title="Pontos por jogo", grid=True, gridColor=theme.LINE, domain=False,
                      ticks=False, labelColor=theme.MUTED, titleColor=theme.MUTED)
    y = alt.Y("team:N", sort=order, title=None,
              axis=alt.Axis(ticks=False, domain=False, labelColor=theme.INK, labelFontSize=12))

    link = alt.Chart(df).mark_rule(color=theme.LINE, strokeWidth=4).encode(
        y=y, x=alt.X("away:Q", scale=scale, axis=x_axis), x2="home:Q")

    long = df.melt(id_vars="team", value_vars=["home", "away"], var_name="where", value_name="ppg")
    long["where"] = long["where"].map({"home": "Casa", "away": "Fora"})
    dots = alt.Chart(long).mark_circle(size=130, opacity=1, stroke=theme.INK, strokeWidth=1).encode(
        y=y,
        x=alt.X("ppg:Q", scale=scale, axis=x_axis),
        color=alt.Color("where:N", scale=alt.Scale(domain=["Casa", "Fora"], range=[theme.TURF, theme.YELLOW]),
                        legend=alt.Legend(title=None, orient="top", direction="horizontal")),
        tooltip=[alt.Tooltip("team:N", title="Equipa"), alt.Tooltip("where:N", title="Local"),
                 alt.Tooltip("ppg:Q", title="Pontos por jogo", format=".2f")],
    )
    return (
        alt.layer(link, dots)
        .properties(height=22 * len(df) + 40)
        .configure(background="transparent")
        .configure_view(stroke=None)
    )

def attack_defense_chart(table: pd.DataFrame):
    df = table.rename(columns={"Equipa": "team", "GM": "scored", "GS": "conceded", "Pts": "points"})
    x_axis = alt.Axis(title="Golos marcados", grid=True, gridColor=theme.LINE, domain=False,
                      ticks=False, labelColor=theme.MUTED, titleColor=theme.MUTED)
    y_axis = alt.Axis(title="Golos sofridos (menos é melhor)", grid=True, gridColor=theme.LINE,
                      domain=False, ticks=False, labelColor=theme.MUTED, titleColor=theme.MUTED)
    x = alt.X("scored:Q", scale=alt.Scale(zero=False), axis=x_axis)
    y = alt.Y("conceded:Q", scale=alt.Scale(zero=False, reverse=True), axis=y_axis)

    dash = dict(color=theme.MUTED, strokeDash=[5, 4], opacity=0.7)
    mean_x = alt.Chart(pd.DataFrame({"v": [float(df["scored"].mean())]})).mark_rule(**dash).encode(
        x=alt.X("v:Q", scale=alt.Scale(zero=False), axis=x_axis))
    mean_y = alt.Chart(pd.DataFrame({"v": [float(df["conceded"].mean())]})).mark_rule(**dash).encode(
        y=alt.Y("v:Q", scale=alt.Scale(zero=False, reverse=True), axis=y_axis))
    points = alt.Chart(df).mark_circle(color=theme.TURF, opacity=0.85).encode(
        x=x, y=y,
        size=alt.Size("points:Q", legend=None, scale=alt.Scale(range=[60, 420])),
        tooltip=[alt.Tooltip("team:N", title="Equipa"), alt.Tooltip("scored:Q", title="Golos marcados"),
                 alt.Tooltip("conceded:Q", title="Golos sofridos"), alt.Tooltip("points:Q", title="Pontos")],
    )
    labels = alt.Chart(df).mark_text(align="left", dx=10, fontSize=11, color=theme.INK).encode(
        x=x, y=y, text="team:N")
    return (
        alt.layer(mean_x, mean_y, points, labels)
        .properties(height=440)
        .configure(background="transparent")
        .configure_view(stroke=None)
    )