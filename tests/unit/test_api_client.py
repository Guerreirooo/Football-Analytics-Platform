import pytest
import requests

from ingestion import api_client
from ingestion.api_client import FootballDataClient, FootballDataError

class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self.url = "https://api.example.test/fake"
        self.text = "corpo da resposta"
        self._payload = payload if payload is not None else {}

    def json(self):
        return self._payload

class FakeSession:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


@pytest.fixture
def sleeps(monkeypatch):
    recorded = []
    monkeypatch.setattr(api_client.time, "sleep", recorded.append)
    return recorded

def make_client(*outcomes, **kwargs):
    client = FootballDataClient(api_key="test-key", min_interval=0, **kwargs)
    client._session = FakeSession(outcomes)
    return client

def test_missing_api_key_fails_fast(monkeypatch):
    monkeypatch.setattr(api_client, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("FOOTBALL_DATA_API_KEY", raising=False)
    with pytest.raises(ValueError, match="FOOTBALL_DATA_API_KEY"):
        FootballDataClient()

def test_token_is_sent_as_header():
    client = FootballDataClient(api_key="secret-token")
    assert client._session.headers["X-Auth-Token"] == "secret-token"

def test_success_returns_json_and_builds_the_url(sleeps):
    client = make_client(FakeResponse(200, {"matches": []}))
    assert client.get_matches("PL", 2024) == {"matches": []}
    call = client._session.calls[0]
    assert call["url"] == "https://api.football-data.org/v4/competitions/PL/matches"
    assert call["params"] == {"season": 2024}
    assert call["timeout"] == client.timeout
    assert sleeps == []

def test_server_error_is_retried(sleeps):
    client = make_client(FakeResponse(500), FakeResponse(200, {"ok": True}))
    assert client.get_competition("PL") == {"ok": True}
    assert sleeps == [2]

def test_gives_up_after_max_retries(sleeps):
    client = make_client(FakeResponse(503), FakeResponse(503), FakeResponse(503))
    with pytest.raises(FootballDataError) as error:
        client.get_competition("PL")
    assert error.value.status_code == 503
    assert sleeps == [2, 4]

def test_rate_limit_waits_a_minute(sleeps):
    client = make_client(FakeResponse(429), FakeResponse(200, {"ok": True}))
    client.get_competition("PL")
    assert sleeps == [60]

@pytest.mark.parametrize("status", [400, 403, 404])
def test_client_errors_are_not_retried(sleeps, status):
    client = make_client(FakeResponse(status))
    with pytest.raises(FootballDataError) as error:
        client.get_competition("PL")
    assert error.value.status_code == status
    assert len(client._session.calls) == 1
    assert sleeps == []

def test_connection_errors_are_retried_then_reported(sleeps):
    boom = requests.exceptions.ConnectionError("rede em baixo")
    client = make_client(boom, boom, boom)
    with pytest.raises(FootballDataError, match="Falha de ligação") as error:
        client.get_competition("PL")
    assert error.value.status_code is None
    assert sleeps == [2, 4]

def test_waits_between_requests(monkeypatch):
    clock = {"now": 100.0}
    waited = []

    def fake_sleep(seconds):
        waited.append(seconds)
        clock["now"] += seconds

    monkeypatch.setattr(api_client.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(api_client.time, "sleep", fake_sleep)

    client = FootballDataClient(api_key="k", min_interval=6.0)
    client._session = FakeSession([FakeResponse(200, {"a": 1}), FakeResponse(200, {"b": 2})])
    client.get_competition("PL")
    client.get_competition("PL")
    assert waited == [6.0]