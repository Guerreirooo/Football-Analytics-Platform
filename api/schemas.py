from datetime import date, datetime
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")

class Page(BaseModel, Generic[T]):
    total: int = Field(description="Total de itens que cumprem os filtros")
    limit: int
    offset: int
    items: list[T]

class SeasonOut(BaseModel):
    start_year: int = Field(description="Ano de início (2024 = época 2024/25)")
    start_date: date
    end_date: date
    matches_finished: int
    matches_total: int
    is_closed: bool = Field(description="True quando todos os jogos estão terminados")

class CompetitionOut(BaseModel):
    code: str
    name: str
    type: str | None
    seasons: list[SeasonOut]

class TeamBrief(BaseModel):
    team_id: int
    name: str
    short_name: str | None
    tla: str | None
    crest_url: str | None

class TeamOut(TeamBrief):
    venue: str | None
    founded: int | None
    club_colors: str | None

class MatchOut(BaseModel):
    match_id: int
    matchday: int | None
    utc_date: datetime
    status: str
    stage: str
    home_team_id: int
    home_team: str
    away_team_id: int
    away_team: str
    home_goals: int | None = Field(description="Nulo em jogos por disputar")
    away_goals: int | None
    home_goals_ht: int | None
    away_goals_ht: int | None
    winner: str | None
    model_config = ConfigDict(json_schema_extra={"example": {
        "match_id": 497410, "matchday": 1, "utc_date": "2024-08-16T19:00:00Z",
        "status": "FINISHED", "stage": "REGULAR_SEASON",
        "home_team_id": 66, "home_team": "Man United",
        "away_team_id": 63, "away_team": "Fulham",
        "home_goals": 1, "away_goals": 0, "home_goals_ht": 0, "away_goals_ht": 0,
        "winner": "HOME_TEAM",
    }})

class StandingRow(BaseModel):
    position: int
    team_id: int
    team: str
    short_name: str | None
    tla: str | None
    crest_url: str | None
    played: int
    won: int
    drawn: int
    lost: int
    goals_for: int
    goals_against: int
    goal_difference: int
    points: int

class StandingsOut(BaseModel):
    competition: str
    season: int
    scope: Literal["TOTAL", "HOME", "AWAY"]
    is_season_closed: bool
    note: str
    table: list[StandingRow]

class ScopeStats(BaseModel):
    played: int
    won: int
    drawn: int
    lost: int
    goals_for: int
    goals_against: int
    goal_difference: int
    points: int
    points_per_game: float

class TeamStatisticsOut(BaseModel):
    team: TeamBrief
    competition: str
    season: int
    position: int | None = Field(description="Posição na classificação total")
    total: ScopeStats
    home: ScopeStats | None
    away: ScopeStats | None

class ErrorBody(BaseModel):
    code: str = Field(description="Código estável do tipo de erro (para os clientes)")
    message: str = Field(description="Mensagem legível")
    details: list[dict] | None = Field(default=None, description="Detalhe por campo (erros 422)")

class ErrorResponse(BaseModel):
    error: ErrorBody
    model_config = ConfigDict(json_schema_extra={"example": {"error": {
        "code": "not_found",
        "message": "Época 2019 não disponível para PL. Disponíveis: 2026, 2025, 2024, 2023",
    }}})

class EvolutionPoint(BaseModel):
    matchday: int
    team: str = Field(description="Nome curto da equipa")
    points: int = Field(description="Pontos acumulados até esta jornada")
    goal_difference: int = Field(description="Diferença de golos acumulada")
    position: int = Field(description="Posição na classificação após esta jornada")

class EvolutionOut(BaseModel):
    competition: str
    season: int
    is_season_closed: bool
    note: str
    items: list[EvolutionPoint]

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Competição, época ou equipa não encontrada"}}
INVALID_PARAMS = {422: {"model": ErrorResponse, "description": "Parâmetros inválidos"}}
LOOKUP_ERRORS = {**NOT_FOUND, **INVALID_PARAMS}