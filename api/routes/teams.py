from typing import Annotated
from fastapi import APIRouter, Path, Query
from api import repository
from api.dependencies import CurrentSeason, Db, Paging
from api.schemas import Page, TeamOut, TeamStatisticsOut, LOOKUP_ERRORS
from api.errors import NotFoundError 

router = APIRouter(prefix="/teams", tags=["teams"])

@router.get("", response_model=Page[TeamOut], summary="Listar equipas", responses=LOOKUP_ERRORS)
def list_teams(
    db: Db,
    season: CurrentSeason,
    paging: Paging,
    q: Annotated[str | None, Query(min_length=2, max_length=50,
                                   description="Pesquisa no nome da equipa")] = None,
):
    total, items = repository.list_teams(db, season.season_id, q, paging.limit, paging.offset)
    return {"total": total, "limit": paging.limit, "offset": paging.offset, "items": items}

def _with_ppg(stats: dict | None) -> dict | None:
    if stats is None:
        return None
    return {**stats, "points_per_game": round(stats["points"] / stats["played"], 2)}

@router.get("/{team_id}/statistics", response_model=TeamStatisticsOut, summary="Estatísticas de uma equipa", responses=LOOKUP_ERRORS)
def team_statistics(team_id: Annotated[int, Path(ge=1)], db: Db, season: CurrentSeason):
    team = repository.get_team(db, team_id)
    if team is None:
        raise NotFoundError(f"Equipa {team_id} não encontrada")

    scopes = repository.get_team_scope_stats(db, season.season_id, team_id)
    if "TOTAL" not in scopes:
        raise NotFoundError(
            f"A equipa {team['name']} não tem jogos terminados em "
            f"{season.competition_code} {season.start_year}"
        )

    table = repository.get_standings(db, season.season_id, "TOTAL")
    position = next((row["position"] for row in table if row["team_id"] == team_id), None)

    return {
        "team": team,
        "competition": season.competition_code,
        "season": season.start_year,
        "position": position,
        "total": _with_ppg(scopes["TOTAL"]),
        "home": _with_ppg(scopes.get("HOME")),
        "away": _with_ppg(scopes.get("AWAY")),
    }