from collections.abc import Iterator
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Query
from sqlalchemy.engine import Connection

from api import repository
from api.repository import SeasonRef
from database.connection import get_engine

def get_db() -> Iterator[Connection]:
    """Uma ligação por pedido, fechada automaticamente no fim."""
    with get_engine().connect() as connection:
        yield connection

Db = Annotated[Connection, Depends(get_db)]

@dataclass(frozen=True)
class Pagination:
    limit: int
    offset: int

def get_pagination(
    limit: Annotated[int, Query(ge=1, le=100, description="Itens por página")] = 20,
    offset: Annotated[int, Query(ge=0, description="Itens a saltar")] = 0,
) -> Pagination:
    return Pagination(limit, offset)

Paging = Annotated[Pagination, Depends(get_pagination)]

def get_season(
    db: Db,
    competition: Annotated[
        str, Query(min_length=2, max_length=10, description="Código da competição (ex.: PL)")
    ] = "PL",
    season: Annotated[
        int | None,
        Query(ge=1900, le=2100,
              description="Ano de início da época (2024 = 2024/25). Omitido = a mais recente"),
    ] = None,
) -> SeasonRef:
    code = competition.upper()
    seasons = repository.list_competition_seasons(db, code)
    if not seasons:
        raise HTTPException(status_code=404, detail=f"Competição '{code}' não encontrada")
    if season is None:
        return seasons[0]
    for ref in seasons:
        if ref.start_year == season:
            return ref
    available = ", ".join(str(ref.start_year) for ref in seasons)
    raise HTTPException(
        status_code=404,
        detail=f"Época {season} não disponível para {code}. Disponíveis: {available}",
    )

CurrentSeason = Annotated[SeasonRef, Depends(get_season)]