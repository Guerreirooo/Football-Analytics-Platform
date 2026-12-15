import os
import requests

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT_SECONDS = 10

class ApiError(Exception):
    """A API devolveu um erro ou não respondeu."""

def _error_message(response) -> str:
    try:
        return response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        return f"A API respondeu {response.status_code}"

def _get(path: str, params: dict | None = None):
    try:
        response = requests.get(f"{API_URL}{path}", params=params, timeout=TIMEOUT_SECONDS)
    except requests.exceptions.RequestException as exc:
        raise ApiError(
            f"Não foi possível contactar a API em {API_URL} ({exc.__class__.__name__})"
        ) from exc
    if response.status_code != 200:
        raise ApiError(_error_message(response))
    return response.json()

def competitions() -> list[dict]:
    return _get("/competitions")

def standings(competition: str, season: int, scope: str = "TOTAL") -> dict:
    return _get("/standings", {"competition": competition, "season": season, "scope": scope})

def team_statistics(team_id: int, competition: str, season: int) -> dict:
    return _get(f"/teams/{team_id}/statistics", {"competition": competition, "season": season})

def evolution(competition: str, season: int) -> dict:
    return _get("/standings/evolution", {"competition": competition, "season": season})