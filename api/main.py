"Arranque: uvicorn api.main:app --reload"

import logging

from fastapi import FastAPI
from sqlalchemy import text

from api.dependencies import Db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title="Football Analytics API",
    version="0.1.0",
    description="Estatísticas de futebol calculadas a partir de dados da football-data.org.",
)

@app.get("/health", tags=["system"])
def health(db: Db):
    "Verifica que a API consegue falar com a base de dados."
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "up"}