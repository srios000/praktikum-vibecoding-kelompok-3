from fastapi.testclient import TestClient

from api.main import app


def test_health() -> None:
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    # SPEC 5.4 adds an "llm" flag, so check the status only instead of the whole body.
    # The llm flag itself is checked in tests/test_api.py.
    assert response.json()["status"] == "ok"
