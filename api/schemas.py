from datetime import date, datetime
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field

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