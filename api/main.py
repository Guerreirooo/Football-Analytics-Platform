"Arranque: uvicorn api.main:app --reload"

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlalchemy import text

from analytics.statistics import apply_views
from api.dependencies import Db
from api.routes import competitions, matches, standings, teams
from api.errors import register_error_handlers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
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
        "resultados e não incluem deduções de pontos."
    ),
    lifespan=lifespan,
)

register_error_handlers(app)
app.include_router(competitions.router)
app.include_router(teams.router)
app.include_router(matches.router)
app.include_router(standings.router)

@app.get("/health", tags=["system"])
def health(db: Db):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "up"}