from typing import Annotated

import pytest
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from api.errors import NotFoundError, register_error_handlers

@pytest.fixture
def client():
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/missing")
    def missing():
        raise NotFoundError("Equipa 7 não encontrada")

    @app.get("/items")
    def items(limit: Annotated[int, Query(ge=1, le=100)] = 20):
        return {"limit": limit}

    @app.get("/db-down")
    def db_down():
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    @app.get("/boom")
    def boom():
        raise RuntimeError("segredo interno")

    return TestClient(app, raise_server_exceptions=False)

def test_not_found(client):
    response = client.get("/missing")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Equipa 7 não encontrada"}}

def test_validation_error_lists_the_field(client):
    response = client.get("/items", params={"limit": 1000})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == "limit"

def test_unknown_route_uses_the_same_format(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "http_404"

def test_method_not_allowed(client):
    response = client.post("/items")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "http_405"

def test_database_down_is_503(client):
    response = client.get("/db-down")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"

def test_unexpected_errors_do_not_leak_details(client):
    response = client.get("/boom")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "segredo" not in response.text