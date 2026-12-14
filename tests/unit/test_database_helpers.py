from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from database import connection
from database.load import _clean, to_records

@pytest.mark.parametrize("missing", [pd.NA, pd.NaT, float("nan"), None])
def test_missing_values_become_none(missing):
    assert _clean(missing) is None

def test_pandas_and_numpy_types_become_python_types():
    timestamp = _clean(pd.Timestamp("2026-01-01T12:00:00Z"))
    assert type(timestamp) is datetime and timestamp.tzinfo is not None
    number = _clean(np.int64(3))
    assert number == 3 and type(number) is int
    assert _clean("texto") == "texto"

def test_to_records_uses_none_for_nulls():
    df = pd.DataFrame({"a": pd.array([1, None], dtype="Int64"), "b": ["x", None]})
    assert to_records(df) == [{"a": 1, "b": "x"}, {"a": None, "b": None}]

def test_build_url_reads_the_environment(monkeypatch):
    monkeypatch.setattr(connection, "load_dotenv", lambda *args, **kwargs: None)
    for name, value in {"POSTGRES_USER": "u", "POSTGRES_PASSWORD": "p@ss/word", "POSTGRES_DB": "d"}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("POSTGRES_HOST", raising=False)
    monkeypatch.delenv("POSTGRES_PORT", raising=False)

    url = connection.build_url()

    assert (url.username, url.password, url.database, url.host, url.port) == (
        "u", "p@ss/word", "d", "localhost", 5432)
    assert "p@ss/word" not in url.render_as_string()

def test_build_url_requires_the_credentials(monkeypatch):
    monkeypatch.setattr(connection, "load_dotenv", lambda *args, **kwargs: None)
    for name in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="POSTGRES_USER"):
        connection.build_url()

def test_engine_has_a_connect_timeout(monkeypatch):
    captured = {}
    monkeypatch.setattr(connection, "build_url", lambda: "postgresql+psycopg://u:p@localhost/d")
    monkeypatch.setattr(connection, "create_engine",
                        lambda url, **kwargs: captured.update(kwargs) or object())
    connection.get_engine.cache_clear()
    try:
        connection.get_engine()
    finally:
        connection.get_engine.cache_clear()  # não deixar o objeto falso em cache
    assert captured["connect_args"]["connect_timeout"] == connection.CONNECT_TIMEOUT_SECONDS