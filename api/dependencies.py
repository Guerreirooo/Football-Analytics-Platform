from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.engine import Connection

from database.connection import get_engine

def get_db() -> Iterator[Connection]:
    "Uma ligação por pedido, fechada automaticamente no fim."
    with get_engine().connect() as connection:
        yield connection

Db = Annotated[Connection, Depends(get_db)]