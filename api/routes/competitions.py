from fastapi import APIRouter
from api import repository
from api.dependencies import Db
from api.schemas import CompetitionOut

router = APIRouter(prefix="/competitions", tags=["competitions"])

@router.get("", response_model=list[CompetitionOut], summary="Listar competições")
def list_competitions(db: Db):
    return repository.list_competitions(db)