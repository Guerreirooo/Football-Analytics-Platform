from typing import Annotated, Literal

from fastapi import APIRouter, Query
from api import repository
from api.dependencies import CurrentSeason, Db
from api.schemas import LOOKUP_ERRORS, EvolutionOut, StandingsOut

router = APIRouter(prefix="/standings", tags=["standings"])

NOTE = "Classificação calculada a partir dos jogos terminados, sem deduções de pontos."

@router.get("", response_model=StandingsOut, summary="Classificação", responses=LOOKUP_ERRORS)
def read_standings(
    db: Db,
    season: CurrentSeason,
    scope: Annotated[Literal["TOTAL", "HOME", "AWAY"],
                     Query(description="Todos os jogos, só em casa ou só fora")] = "TOTAL",
):
    return {
        "competition": season.competition_code,
        "season": season.start_year,
        "scope": scope,
        "is_season_closed": season.is_closed,
        "note": NOTE,
        "table": repository.get_standings(db, season.season_id, scope),
    }

@router.get("/evolution", response_model=EvolutionOut, summary="Evolução da classificação", responses=LOOKUP_ERRORS)
def read_evolution(db: Db, season: CurrentSeason):
    return {
        "competition": season.competition_code,
        "season": season.start_year,
        "is_season_closed": season.is_closed,
        "note": NOTE,
        "items": repository.get_evolution(db, season.competition_code, season.start_year),
    }