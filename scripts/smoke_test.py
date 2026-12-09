"""Teste de fumo da API: endpoints, erros e documentação.

Uso (com a API a correr noutro terminal): python scripts/smoke_test.py
"""

import sys

import requests

BASE = "http://127.0.0.1:8000"
total = 0
failures = 0


def check(name: str, condition: bool, detail: str = "") -> None:
    global total, failures
    total += 1
    if condition:
        print(f"  OK     {name}")
    else:
        failures += 1
        print(f"  FALHA  {name} {detail}")


def get(path: str, **params) -> requests.Response:
    return requests.get(f"{BASE}{path}", params=params, timeout=10)


def is_error(resp: requests.Response, status: int, code: str) -> bool:
    """Um erro válido tem o HTTP certo e o formato {"error": {"code", "message"}}."""
    try:
        error = resp.json()["error"]
    except (ValueError, KeyError, TypeError):
        return False
    return resp.status_code == status and error.get("code") == code and "message" in error


def ref_of(spec: dict, path: str, status: str) -> str:
    try:
        return spec["paths"][path]["get"]["responses"][status]["content"][
            "application/json"]["schema"]["$ref"]
    except KeyError:
        return ""


def main() -> int:
    try:
        health = get("/health")
    except requests.ConnectionError:
        print("A API não responde em", BASE, "(corre: uvicorn api.main:app --reload)")
        return 2

    print("Saúde")
    check("/health devolve ok", health.status_code == 200
          and health.json() == {"status": "ok", "database": "up"})

    print("Competições")
    competitions = get("/competitions").json()
    pl = next((c for c in competitions if c["code"] == "PL"), {"seasons": []})
    seasons = {s["start_year"]: s for s in pl["seasons"]}
    check("PL tem as épocas 2023 a 2026", {2023, 2024, 2025, 2026} <= set(seasons))
    check("2023 a 2025 estão fechadas com 380 jogos",
          all(seasons.get(y, {}).get("is_closed") and seasons[y]["matches_finished"] == 380
              for y in (2023, 2024, 2025)))
    check("2026 está em curso", seasons.get(2026, {}).get("is_closed") is False)

    print("Classificação")
    table = get("/standings", season=2024).json()["table"]
    check("2024 tem 20 equipas", len(table) == 20)
    check("1.º Liverpool com 84 pontos",
          table[0]["short_name"] == "Liverpool" and table[0]["points"] == 84)
    check("2.º Arsenal com 74 pontos",
          table[1]["short_name"] == "Arsenal" and table[1]["points"] == 74)
    home = get("/standings", season=2024, scope="HOME").json()["table"]
    check("HOME: Liverpool lidera com 46 pontos",
          home[0]["short_name"] == "Liverpool" and home[0]["points"] == 46)

    print("Jogos e paginação")
    page = get("/matches", season=2024, limit=2).json()
    check("total 380 e 2 itens", page["total"] == 380 and len(page["items"]) == 2)
    check("1.º jogo é o 497410 (Man United 1-0 Fulham)",
          page["items"][0]["match_id"] == 497410)
    check("filtro team_id=57 dá 38 jogos",
          get("/matches", season=2024, team_id=57, limit=1).json()["total"] == 38)
    beyond = get("/matches", season=2024, limit=5, offset=380).json()
    check("página além do fim devolve lista vazia", beyond["items"] == [] and beyond["total"] == 380)
    ids = [m["match_id"] for offset in (0, 3)
           for m in get("/matches", season=2024, limit=3, offset=offset).json()["items"]]
    check("paginação estável (6 ids distintos)", len(set(ids)) == 6)
    timed = get("/matches", season=2026, status="TIMED", limit=1).json()["items"]
    check("jogo por disputar tem golos nulos", bool(timed) and timed[0]["home_goals"] is None)

    print("Equipas")
    stats = get("/teams/57/statistics", season=2024).json()
    check("Arsenal 2024: 2.º lugar, 74 pontos",
          stats["position"] == 2 and stats["total"]["points"] == 74)
    check("Arsenal 2024: 39 pontos em casa e 35 fora",
          stats["home"]["points"] == 39 and stats["away"]["points"] == 35)
    check("pesquisa q=man devolve 2 equipas",
          get("/teams", season=2024, q="man").json()["total"] == 2)

    print("Erros (formato único)")
    r = get("/matches", limit=1000)
    check("limit=1000 -> 422 validation_error", is_error(r, 422, "validation_error"))
    check("  details indica o campo 'limit'",
          any(d.get("field") == "limit" for d in r.json().get("error", {}).get("details", [])))
    check("scope=XX -> 422", is_error(get("/standings", scope="XX"), 422, "validation_error"))
    r = get("/teams/abc/statistics")
    check("team_id=abc -> 422", is_error(r, 422, "validation_error"))
    check("competition=XX -> 404 not_found",
          is_error(get("/standings", competition="XX"), 404, "not_found"))
    r = get("/standings", season=2019)
    check("season=2019 -> 404 com épocas disponíveis",
          is_error(r, 404, "not_found") and "Disponíveis" in r.json()["error"]["message"])
    check("equipa inexistente -> 404 not_found",
          is_error(get("/teams/999999/statistics"), 404, "not_found"))
    check("rota inexistente -> 404 http_404",
          is_error(get("/rota-inexistente"), 404, "http_404"))

    print("Documentação OpenAPI")
    spec = get("/openapi.json").json()
    tags = spec.get("tags", [])
    check("5 tags com descrição", len(tags) >= 5 and all("description" in t for t in tags))
    operations = [op for path in spec["paths"].values() for op in path.values()]
    check("todas as rotas têm resumo", all("summary" in op for op in operations))
    check("todas documentam 500 e 503",
          all({"500", "503"} <= set(op["responses"]) for op in operations))
    for path in ("/teams", "/teams/{team_id}/statistics", "/matches", "/standings"):
        responses = spec["paths"][path]["get"]["responses"]
        check(f"{path} documenta 404 e 422", {"404", "422"} <= set(responses))
    check("o 422 documentado usa ErrorResponse",
          ref_of(spec, "/matches", "422").endswith("ErrorResponse"))

    print(f"\n{total} verificações, {failures} falha(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())