import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from dashboard import api_client, charts, components, data, theme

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

def render_race(frame, is_closed):
    st.subheader("A corrida pela classificação")
    panel = st.container(key="race")
    if frame.empty:
        with panel:
            st.html('<p class="race-title">Ainda não há jornadas terminadas.</p>')
        return
    chosen = st.multiselect("Equipas em destaque", sorted(frame["Equipa"].unique()),
                            default=data.top_teams(frame, 3), max_selections=6, key="race_teams")
    show_context = st.toggle("Mostrar as restantes equipas em fundo", value=False, key="race_context")
    with panel:
        st.html(
            f'<p class="race-title">{html.escape(data.race_headline(frame, is_closed))}</p>'
            '<p class="race-sub">Cada linha é uma equipa: quanto mais alto, melhor classificada. '
            'Cada faixa de relva é uma jornada.</p>'
        )
        st.altair_chart(charts.race_chart(frame, chosen, show_context), theme=None)

def render_standings(code, year, total):
    left, right = st.columns([3, 1], gap="large")
    with left:
        st.subheader("Classificação")
        scope = st.radio("Âmbito", list(data.SCOPE_LABELS), format_func=data.SCOPE_LABELS.get,
                         horizontal=True, key="table_scope", label_visibility="collapsed")
        standings = total if scope == "TOTAL" else load_standings(code, year, scope)
        st.html(components.standings_html(standings, data.SCOPE_LABELS[scope], show_zones=scope == "TOTAL"))
        legend = "GM: golos marcados. GS: golos sofridos. DG: diferença de golos."
        if scope == "TOTAL":
            legend += " Barra amarela: líder. Barra vermelha: três últimos lugares."
        st.caption(legend)
    with right:
        st.subheader("Resultados da época")
        summary = data.league_summary(load_standings(code, year, "HOME"))
        if summary is None:
            st.info("Ainda não há jogos terminados.")
        else:
            st.html(components.league_split_html(summary))
            st.write(
                f"{data.pt_number(summary['home_goals'])} golos por jogo da equipa da casa e "
                f"{data.pt_number(summary['away_goals'])} da visitante, em {summary['matches']} jogos."
            )

def render_attack_defense_tab(total):
    st.caption("Cada ponto é uma equipa e o tamanho é o número de pontos. Em cima à direita estão as equipas "
               "que marcam mais e sofrem menos. As linhas tracejadas são a média da liga.")
    st.altair_chart(charts.attack_defense_chart(data.standings_table(total)), theme=None)

def render_home_away_tab(code, year):
    table = data.home_away_table(load_standings(code, year, "HOME"), load_standings(code, year, "AWAY"))
    if table.empty:
        st.info("Ainda não há jogos suficientes em casa e fora.")
        return
    st.caption("Pontos por jogo em casa e fora. As equipas estão ordenadas pela maior vantagem de jogar em casa.")
    st.altair_chart(charts.home_away_chart(table), theme=None)

def render_team_tab(code, year, teams):
    team_id = st.selectbox("Equipa", list(teams), format_func=teams.get, key="team_single")
    stats = load_team_statistics(team_id, code, year)
    st.html(components.team_header_html(stats))
    st.write(data.team_sentence(stats))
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
    st.html(components.comparison_html(
        load_team_statistics(team_a, code, year), load_team_statistics(team_b, code, year)))

def main() -> None:
    st.set_page_config(page_title="Football Analytics", layout="wide")
    st.html(theme.APP_CSS)

    competitions = load_competitions()
    if not competitions:
        st.warning("A base de dados ainda não tem competições. "
                   "Corre o pipeline: `docker compose --profile tools run --rm pipeline`.")
        st.stop()

    head, competition_column, season_column = st.columns([5, 2, 1.6], vertical_alignment="bottom")
    names = {c["code"]: c["name"] for c in competitions}
    code = competition_column.selectbox("Competição", list(names), format_func=names.get, key="competition")
    seasons = {s["start_year"]: s for c in competitions if c["code"] == code for s in c["seasons"]}
    if not seasons:
        st.info("Esta competição ainda não tem épocas.")
        st.stop()
    year = season_column.selectbox("Época", list(seasons), format_func=data.season_label, key="season")
    season = seasons[year]
    with head:
        st.title(f"{names[code]} {data.season_label(year)}")
        state = "fechada" if season["is_closed"] else "em curso"
        st.caption(f"Época {state}: {season['matches_finished']} de {season['matches_total']} jogos terminados.")

    total = load_standings(code, year, "TOTAL")
    if not total["table"]:
        st.info("Esta época ainda não tem jogos terminados.")
        st.stop()
    teams = data.team_options(total)

    render_standings(code, year, total)
    render_race(data.evolution_frame(load_evolution(code, year)), season["is_closed"])

    tabs = st.tabs(["Ataque e defesa", "Casa e fora", "Uma equipa", "Comparar equipas"])
    with tabs[0]:
        render_attack_defense_tab(total)
    with tabs[1]:
        render_home_away_tab(code, year)
    with tabs[2]:
        render_team_tab(code, year, teams)
    with tabs[3]:
        render_compare_tab(code, year, teams)

try:
    main()
except api_client.ApiError as error:
    st.error(str(error))
    st.caption("Confirma que a API está a correr (`docker compose up -d`).")
    if st.button("Tentar de novo"):
        st.cache_data.clear()
        st.rerun()