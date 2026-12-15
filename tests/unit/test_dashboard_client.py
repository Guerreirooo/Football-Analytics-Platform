import pytest
import requests

from dashboard import api_client

class FakeResponse:
    def __init__(self, status_code=200, payload=None, has_json=True):
        self.status_code = status_code
        self._payload = payload
        self._has_json = has_json

    def json(self):
        if not self._has_json:
            raise ValueError("sem JSON")
        return self._payload

def patch_get(monkeypatch, outcome):
    calls = []

    def fake_get(url, params=None, timeout=None):
        calls.append((url, params, timeout))
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(api_client.requests, "get", fake_get)
    monkeypatch.setattr(api_client, "API_URL", "http://api.test")
    return calls

def test_each_function_calls_the_right_endpoint(monkeypatch):
    calls = patch_get(monkeypatch, FakeResponse(200, {"ok": True}))
    api_client.competitions()
    api_client.standings("PL", 2024, "HOME")
    api_client.team_statistics(57, "PL", 2024)
    api_client.evolution("PL", 2024)
    timeout = api_client.TIMEOUT_SECONDS
    assert calls == [
        ("http://api.test/competitions", None, timeout),
        ("http://api.test/standings", {"competition": "PL", "season": 2024, "scope": "HOME"}, timeout),
        ("http://api.test/teams/57/statistics", {"competition": "PL", "season": 2024}, timeout),
        ("http://api.test/standings/evolution", {"competition": "PL", "season": 2024}, timeout),
    ]

def test_the_api_error_message_reaches_the_user(monkeypatch):
    error = {"error": {"code": "not_found", "message": "Época 2019 não disponível"}}
    patch_get(monkeypatch, FakeResponse(404, error))
    with pytest.raises(api_client.ApiError, match="Época 2019 não disponível"):
        api_client.competitions()

def test_non_json_errors_get_a_generic_message(monkeypatch):
    patch_get(monkeypatch, FakeResponse(502, has_json=False))
    with pytest.raises(api_client.ApiError, match="502"):
        api_client.competitions()

def test_an_unreachable_api_is_reported_with_its_address(monkeypatch):
    patch_get(monkeypatch, requests.exceptions.ConnectionError("recusada"))
    with pytest.raises(api_client.ApiError, match="http://api.test"):
        api_client.competitions()