import pytest
pytest.importorskip("streamlit")
import streamlit as st 

from streamlit.testing.v1 import AppTest
from pathlib import Path
from dashboard import api_client
from tests.api_responses import (
    COMPETITIONS, EVOLUTION, standings_response, team_statistics_response,
)

APP = Path(__file__).resolve().parents[2] / "dashboard" / "app.py"

def fake_get(path, params=None):
    params = params or {}
    if path == "/competitions":
        return COMPETITIONS
    if path == "/standings":
        return standings_response(params["scope"])
    if path == "/standings/evolution":
        return EVOLUTION
    if path.startswith("/teams/") and path.endswith("/statistics"):
        return team_statistics_response(int(path.split("/")[2]))
    raise AssertionError(f"pedido inesperado: {path}")

@pytest.fixture(autouse=True)
def clear_streamlit_cache():
    st.cache_data.clear()
    yield
    st.cache_data.clear()

def test_the_dashboard_renders_with_data_from_the_api(monkeypatch):
    monkeypatch.setattr(api_client, "_get", fake_get)
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    assert not at.error
    assert len(at.tabs) == 5
    assert "Football Analytics" in at.title[0].value

def test_the_dashboard_shows_an_error_when_the_api_is_down(monkeypatch):
    def api_down(path, params=None):
        raise api_client.ApiError("Não foi possível contactar a API")

    monkeypatch.setattr(api_client, "_get", api_down)
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    assert len(at.error) == 1 and "API" in at.error[0].value