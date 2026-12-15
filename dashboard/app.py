"O dashboard nunca acede diretamente à base de dados"

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import altair as alt
import streamlit as st

from dashboard import api_client, data

CACHE_SECONDS = 60

@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def load_competitions():
    return api_client.competitions()

@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def load_standings(competition, season, scope):
    return api_client.standings(competition, season, scope)

@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def load_team_statistics(team_id, competition, season):
    return api_client.team_statistics(team_id, competition, season)

@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def load_evolution(competition, season):
    return api_client.evolution(competition, season)

def render_standings_tab(code, year, total):
    scope = st.radio("Âmbito", list(data.SCOPE_LABELS), format_func=data.SCOPE_LABELS.get,
                     horizontal=True, key="table_scope")
    standings = total if scope == "TOTAL" else load_standings(code, year, scope)
    st.dataframe(data.standings_table(standings), hide_index=True)
    st.subheader("Golos marcados e sofridos")
    st.bar_chart(data.goals_chart_data(standings), x="Equipa", y="Golos", color="Tipo",
                 stack=False, sort=False)

def render_home_away_tab(code, year):
    table = data.home_away_table(load_standings(code, year, "HOME"), load_standings(code, year, "AWAY"))
    if table.empty:
        st.info("Ainda não há jogos suficientes em casa e fora.")
        return
    st.caption("Pontos por jogo em casa e fora, ordenados pela maior vantagem de jogar em casa.")
    st.bar_chart(data.home_away_chart_data(table), x="Equipa", y="Pontos por jogo", color="Local",
                 stack=False, sort=False)
    st.dataframe(table, hide_index=True)

def render_team_tab(code, year, teams):
    team_id = st.selectbox("Equipa", list(teams), format_func=teams.get, key="team_single")
    stats = load_team_statistics(team_id, code, year)
    total = stats["total"]
    columns = st.columns(4)
    columns[0].metric("Posição", stats["position"])
    columns[1].metric("Pontos", total["points"], help=f"{total['points_per_game']:.2f} pontos por jogo")
    columns[2].metric("Golos marcados", total["goals_for"])
    columns[3].metric("Golos sofridos", total["goals_against"])
    st.dataframe(data.team_scopes_table(stats), hide_index=True)

def render_compare_tab(code, year, teams):
    ids = list(teams)
    left, right = st.columns(2)
    team_a = left.selectbox("Equipa A", ids, format_func=teams.get, index=0, key="compare_a")
    team_b = right.selectbox("Equipa B", ids, format_func=teams.get,
                             index=min(1, len(ids) - 1), key="compare_b")
    if team_a == team_b:
        st.info("Escolhe duas equipas diferentes.")
        return
    stats_a = load_team_statistics(team_a, code, year)
    stats_b = load_team_statistics(team_b, code, year)
    st.dataframe(data.comparison_table(stats_a, stats_b))
    st.bar_chart(data.comparison_chart_data(stats_a, stats_b), x="Métrica", y="Valor",
                 color="Equipa", stack=False, sort=False)

def render_evolution_tab(code, year):
    frame = data.evolution_frame(load_evolution(code, year))
    if frame.empty:
        st.info("Ainda não há jornadas terminadas.")
        return
    chosen = st.multiselect("Equipas", sorted(frame["Equipa"].unique()),
                            default=data.top_teams(frame), key="evolution_teams")
    view = frame[frame["Equipa"].isin(chosen)]
    if view.empty:
        st.info("Escolhe pelo menos uma equipa.")
        return
    st.subheader("Pontos acumulados")
    st.line_chart(view, x="Jornada", y="Pontos", color="Equipa")
    st.subheader("Posição na classificação")
    chart = alt.Chart(view).mark_line(point=True).encode(
        x=alt.X("Jornada:Q", title="Jornada"),
        y=alt.Y("Posição:Q", scale=alt.Scale(reverse=True), title="Posição (1 = líder)"),
        color=alt.Color("Equipa:N"),
        tooltip=["Equipa", "Jornada", "Posição", "Pontos"],
    )
    st.altair_chart(chart)

def main() -> None:
    st.set_page_config(page_title="Football Analytics", page_icon="⚽", layout="wide")
    st.title("Football Analytics Platform")

    competitions = load_competitions()
    if not competitions:
        st.warning("A base de dados ainda não tem competições. "
                   "Corre o pipeline: `docker compose --profile tools run --rm pipeline`.")
        st.stop()

    with st.sidebar:
        st.header("Filtros")
        names = {c["code"]: c["name"] for c in competitions}
        code = st.selectbox("Competição", list(names), format_func=names.get, key="competition")
        seasons = {s["start_year"]: s for c in competitions if c["code"] == code for s in c["seasons"]}
        if not seasons:
            st.info("Esta competição ainda não tem épocas.")
            st.stop()
        year = st.selectbox("Época", list(seasons), format_func=data.season_label, key="season")
        season = seasons[year]
        state = "fechada" if season["is_closed"] else "em curso"
        st.caption(f"Época {state}: {season['matches_finished']}/{season['matches_total']} jogos terminados.")
        st.caption("Classificações calculadas a partir dos resultados, sem deduções de pontos.")

    total = load_standings(code, year, "TOTAL")
    if not total["table"]:
        st.info("Esta época ainda não tem jogos terminados.")
        st.stop()
    teams = data.team_options(total)

    tabs = st.tabs(["Classificação", "Casa vs fora", "Equipa", "Comparar equipas", "Evolução"])
    with tabs[0]:
        render_standings_tab(code, year, total)
    with tabs[1]:
        render_home_away_tab(code, year)
    with tabs[2]:
        render_team_tab(code, year, teams)
    with tabs[3]:
        render_compare_tab(code, year, teams)
    with tabs[4]:
        render_evolution_tab(code, year)

    st.caption(f"Dados: football-data.org (plano gratuito) · API: {api_client.API_URL}")

try:
    main()
except api_client.ApiError as error:
    st.error(str(error))
    st.caption("Confirma que a API está a correr (`docker compose up -d`) e recarrega a página.")