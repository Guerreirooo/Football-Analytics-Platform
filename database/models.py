from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String, Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Competition(Base):
    __tablename__ = "competitions"

    competition_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    code: Mapped[str] = mapped_column(String(10), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    type: Mapped[str | None] = mapped_column(String(30))


class Season(Base):
    __tablename__ = "seasons"
    __table_args__ = (
        UniqueConstraint("competition_id", "start_year", name="uq_seasons_competition_year"),
    )

    season_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    competition_id: Mapped[int] = mapped_column(ForeignKey("competitions.competition_id"))
    start_year: Mapped[int]
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)


class Team(Base):
    __tablename__ = "teams"

    team_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(100))
    short_name: Mapped[str | None] = mapped_column(String(100))
    tla: Mapped[str | None] = mapped_column(String(10))
    crest_url: Mapped[str | None] = mapped_column(Text)
    address: Mapped[str | None] = mapped_column(Text)
    website: Mapped[str | None] = mapped_column(Text)
    founded: Mapped[int | None]
    club_colors: Mapped[str | None] = mapped_column(String(100))
    venue: Mapped[str | None] = mapped_column(String(150))


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint("home_team_id <> away_team_id", name="ck_matches_distinct_teams"),
        CheckConstraint("home_goals >= 0 AND away_goals >= 0", name="ck_matches_goals_non_negative"),
        CheckConstraint("winner IN ('HOME_TEAM', 'AWAY_TEAM', 'DRAW')", name="ck_matches_winner_values"),
        Index("ix_matches_home_team_id", "home_team_id"),
        Index("ix_matches_away_team_id", "away_team_id"),
        Index("ix_matches_season_status", "season_id", "status"),
    )

    match_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.season_id"))
    matchday: Mapped[int | None]
    stage: Mapped[str] = mapped_column(String(30))
    utc_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20))  # sem CHECK: ver docs/data_model.md
    home_team_id: Mapped[int] = mapped_column(ForeignKey("teams.team_id"))
    away_team_id: Mapped[int] = mapped_column(ForeignKey("teams.team_id"))
    winner: Mapped[str | None] = mapped_column(String(10))
    duration: Mapped[str | None] = mapped_column(String(20))
    home_goals: Mapped[int | None]
    away_goals: Mapped[int | None]
    home_goals_ht: Mapped[int | None]
    away_goals_ht: Mapped[int | None]
    last_updated: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ApiStanding(Base):
    "Classificação oficial da API"

    __tablename__ = "api_standings"

    season_id: Mapped[int] = mapped_column(
        ForeignKey("seasons.season_id"), primary_key=True, autoincrement=False
    )
    type: Mapped[str] = mapped_column(String(10), primary_key=True)  # TOTAL/HOME/AWAY
    team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.team_id"), primary_key=True, autoincrement=False
    )
    stage: Mapped[str] = mapped_column(String(30))
    position: Mapped[int]
    played_games: Mapped[int]
    won: Mapped[int]
    draw: Mapped[int]
    lost: Mapped[int]
    points: Mapped[int]
    goals_for: Mapped[int]
    goals_against: Mapped[int]
    goal_difference: Mapped[int]
    form: Mapped[str | None] = mapped_column(String(20))