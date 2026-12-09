from typing import Annotated
from fastapi import APIRouter, Query
from api import repository
from api.dependencies import CurrentSeason, Db, Paging
from api.schemas import MatchOut, Page, LOOKUP_ERRORS

router = APIRouter(prefix="/matches", tags=["matches"])

@router.get("", response_model=Page[MatchOut], summary="Listar jogos", responses=LOOKUP_ERRORS)
def list_matches(
    db: Db,
    season: CurrentSeason,
    paging: Paging,
    team_id: Annotated[int | None, Query(ge=1, description="Jogos em que a equipa participa")] = None,
    status: Annotated[str | None, Query(max_length=20, description="Ex.: FINISHED, TIMED")] = None,
    matchday: Annotated[int | None, Query(ge=1, le=60, description="Jornada")] = None,
):
    total, items = repository.list_matches(
        db, season.season_id, team_id, status, matchday, paging.limit, paging.offset
    )
    return {"total": total, "limit": paging.limit, "offset": paging.offset, "items": items}