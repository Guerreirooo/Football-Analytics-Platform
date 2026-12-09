"Arranque: uvicorn api.main:app --reload"

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from analytics.statistics import apply_views
from api.dependencies import Db
from api.errors import register_error_handlers
from api.routes import competitions, matches, standings, teams
from api.schemas import ErrorResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

TAGS = [
    {"name": "competitions", "description": "Competições e épocas disponíveis."},
    {"name": "teams", "description": "Equipas de uma época e as suas estatísticas."},
    {"name": "matches", "description": "Jogos, com filtros e paginação."},
    {"name": "standings", "description": "Classificação calculada a partir dos resultados."},
    {"name": "system", "description": "Estado da API."},
]

@asynccontextmanager
async def lifespan(app: FastAPI):
    "Garante que as vistas SQL existem"
    try:
        apply_views()
    except Exception:
        logger.exception("Não foi possível aplicar as vistas SQL (a base de dados está a correr?)")
    yield


app = FastAPI(
    title="Football Analytics API",
    version="0.1.0",
    description=(
        "Estatísticas de futebol calculadas a partir de dados da football-data.org.\n\n"
        "As classificações medem o desempenho desportivo: calculam-se a partir dos "
        "resultados e não incluem deduções de pontos.\n\n"
        "Todos os erros têm o formato `{\"error\": {\"code\", \"message\", \"details\"}}`."
    ),
    openapi_tags=TAGS,
    responses={
        500: {"model": ErrorResponse, "description": "Erro interno do servidor"},
        503: {"model": ErrorResponse, "description": "Base de dados indisponível"},
    },
    lifespan=lifespan,
)

register_error_handlers(app)
app.include_router(competitions.router)
app.include_router(teams.router)
app.include_router(matches.router)
app.include_router(standings.router)


@app.get("/health", tags=["system"], summary="Estado da API")
def health(db: Db):
    "Verifica que a API consegue falar com a base de dados"
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "up"}