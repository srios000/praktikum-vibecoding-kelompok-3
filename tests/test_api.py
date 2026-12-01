"""API contract, SPEC.md section 5.2 and 5.4. Skipped until POST /api/process exists."""

import json

import pytest

from tests.conftest import SYNTHETIC, pasted, synthetic_rows

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402

pytestmark = pytest.mark.slow

RUN_RESULT_KEYS = {
    "articles", "summaries", "clusters", "points", "failures", "k", "silhouette", "seconds",
}


@pytest.fixture
def client():
    if "/api/process" not in {getattr(r, "path", None) for r in app.routes}:
        pytest.skip("belum ada: POST /api/process")
    return TestClient(app)


def settings(**override):
    base = {"summary_sentences": 3, "summary_method": "extractive", "k": None}
    return base | override


def test_health_reports_llm_flag(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert isinstance(body["llm"], bool)


def test_process_pasted_text_returns_run_result(client):
    payload = {"urls": [], "texts": [pasted(synthetic_rows()[:6])], "settings": settings()}
    response = client.post("/api/process", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert RUN_RESULT_KEYS <= body.keys()
    assert len(body["articles"]) == 6


def test_process_csv_upload_as_multipart(client):
    payload = {"urls": [], "texts": [], "settings": settings()}
    with SYNTHETIC.open("rb") as f:
        response = client.post(
            "/api/process",
            data={"payload": json.dumps(payload)},
            files={"csv": ("news.csv", f, "text/csv")},
        )
    assert response.status_code == 200
    assert len(response.json()["articles"]) == 45


def test_more_than_100_articles_is_rejected_with_a_message(client):
    rows = synthetic_rows()
    many = [pasted(rows * 3)]  # 135 articles
    response = client.post("/api/process", json={"urls": [], "texts": many, "settings": settings()})
    assert 400 <= response.status_code < 500
    assert "100" in response.text


@pytest.mark.parametrize(
    "bad",
    [
        {"summary_sentences": 0},
        {"summary_sentences": 4},
        {"k": 2},
        {"k": 9},
        {"summary_method": "magic"},
    ],
)
def test_out_of_range_settings_are_rejected(client, bad):
    payload = {"urls": [], "texts": [pasted(synthetic_rows()[:6])], "settings": settings(**bad)}
    assert client.post("/api/process", json=payload).status_code == 422


def test_per_article_failures_are_in_a_successful_response(client):
    texts = [pasted(synthetic_rows()[:5]) + "\n---\nJudul\nTerlalu pendek."]
    payload = {"urls": [], "texts": texts, "settings": settings()}
    response = client.post("/api/process", json=payload)
    assert response.status_code == 200
    assert response.json()["failures"] == [
        {"input_ref": "Pasted article 6", "reason": "Text too short to summarize"}
    ]
