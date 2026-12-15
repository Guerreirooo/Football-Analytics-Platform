from fastapi.testclient import TestClient
from api.main import app

EXPECTED_PATHS = {"/competitions", "/teams", "/teams/{team_id}/statistics",
                  "/matches", "/standings", "/health", "/standings/evolution"}
LOOKUP_PATHS = ["/teams", "/teams/{team_id}/statistics", "/matches", "/standings", "/standings/evolution"]

def spec() -> dict:
    return TestClient(app).get("/openapi.json").json()

def test_openapi_lists_the_documented_endpoints():
    assert set(spec()["paths"]) == EXPECTED_PATHS

def test_every_operation_has_a_summary_and_documents_server_errors():
    for path, methods in spec()["paths"].items():
        for method, operation in methods.items():
            assert operation.get("summary"), f"{method.upper()} {path} sem resumo"
            assert {"500", "503"} <= set(operation["responses"]), f"{path} sem 500/503"

def test_lookup_endpoints_document_the_error_format():
    for path in LOOKUP_PATHS:
        responses = spec()["paths"][path]["get"]["responses"]
        assert {"404", "422"} <= set(responses)
        schema = responses["422"]["content"]["application/json"]["schema"]
        assert schema["$ref"].endswith("ErrorResponse")