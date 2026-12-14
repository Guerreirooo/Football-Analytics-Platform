import json
import sys
import pytest

from ingestion import extract
from ingestion.api_client import FootballDataError

TIMESTAMP = "20260101T000000Z"

class FakeClient:
    def __init__(self, failing=()):
        self.failing = set(failing)
        self.calls = []

    def _call(self, name, *args):
        self.calls.append((name, *args))
        if name in self.failing:
            raise FootballDataError(f"{name} falhou", 500)
        return {"endpoint": name, "args": list(args)}

    def get_competition(self, code):
        data = self._call("competition", code)
        data["currentSeason"] = {"startDate": "2026-08-21"}
        return data

    def get_teams(self, code, season):
        return self._call("teams", code, season)

    def get_matches(self, code, season):
        return self._call("matches", code, season)

    def get_standings(self, code, season):
        return self._call("standings", code, season)


@pytest.fixture
def raw_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(extract, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(extract, "RAW_DIR", tmp_path / "data" / "raw")
    return tmp_path / "data" / "raw"

def test_current_season_year_comes_from_the_start_date():
    assert extract.current_season_year({"currentSeason": {"startDate": "2026-08-21"}}) == 2026

def test_writes_one_json_per_endpoint(raw_dir):
    failures = extract.extract_competition(FakeClient(), "PL", [2024], TIMESTAMP)
    assert failures == []
    assert (raw_dir / "PL" / f"competition_{TIMESTAMP}.json").exists()
    for name in ("teams", "matches", "standings"):
        path = raw_dir / "PL" / "2024" / f"{name}_{TIMESTAMP}.json"
        assert json.loads(path.read_text(encoding="utf-8"))["endpoint"] == name

def test_only_current_season_makes_four_requests(raw_dir):
    client = FakeClient()
    extract.extract_competition(client, "PL", None, TIMESTAMP)
    assert client.calls == [
        ("competition", "PL"),
        ("teams", "PL", 2026),
        ("matches", "PL", 2026),
        ("standings", "PL", 2026),
    ]

def test_a_failure_is_recorded_and_the_rest_continues(raw_dir):
    failures = extract.extract_competition(FakeClient(failing={"matches"}), "PL", [2024], TIMESTAMP)
    assert failures == ["PL 2024 matches"]
    assert (raw_dir / "PL" / "2024" / f"teams_{TIMESTAMP}.json").exists()
    assert (raw_dir / "PL" / "2024" / f"standings_{TIMESTAMP}.json").exists()
    assert not (raw_dir / "PL" / "2024" / f"matches_{TIMESTAMP}.json").exists()

def test_without_the_competition_the_current_season_is_unknown(raw_dir):
    client = FakeClient(failing={"competition"})
    failures = extract.extract_competition(client, "PL", None, TIMESTAMP)
    assert failures == ["PL competition"]
    assert client.calls == [("competition", "PL")]

def test_exit_code_is_0_on_success_and_1_on_failure(raw_dir, monkeypatch):
    monkeypatch.setattr(extract, "setup_logging", lambda: None)
    monkeypatch.setattr(sys, "argv", ["extract", "--only-current"])

    monkeypatch.setattr(extract, "FootballDataClient", lambda: FakeClient())
    assert extract.main() == 0

    monkeypatch.setattr(extract, "FootballDataClient", lambda: FakeClient(failing={"matches"}))
    assert extract.main() == 1

def test_seasons_and_only_current_are_mutually_exclusive(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["extract", "--seasons", "2024", "--only-current"])
    with pytest.raises(SystemExit) as exit_info:
        extract.parse_args()
    assert exit_info.value.code == 2