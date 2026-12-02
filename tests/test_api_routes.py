"""api/main.py with a fake pipeline, so the routes can be tested before core.pipeline exists.

tests/test_api.py runs the same contract against the real pipeline.
"""

import json
import sys

import pytest
from fastapi.testclient import TestClient

from api.main import app, get_pipeline
from core.ingest import parse_csv, parse_texts
from core.models import RunResult
from tests.conftest import SYNTHETIC, pasted, synthetic_rows


class FakePipeline:
    """Parses the input with core.ingest and returns it without summaries or clusters."""

    def __init__(self):
        self.calls = []

    def __call__(self, urls, texts, csv_bytes, summary_sentences, summary_method, k):
        self.calls.append(
            dict(
                urls=urls,
                texts=texts,
                csv_bytes=csv_bytes,
                summary_sentences=summary_sentences,
                summary_method=summary_method,
                k=k,
            )
        )
        articles, failures = [], []
        for raw in texts:
            a, f = parse_texts(raw)
            articles += a
            failures += f
        if csv_bytes:
            a, f = parse_csv(csv_bytes)
            articles += a
            failures += f
        return RunResult(articles, [], [], [], failures, k=k or 3, silhouette=None, seconds=0.1)


@pytest.fixture
def fake():
    pipeline = FakePipeline()
    app.dependency_overrides[get_pipeline] = lambda: pipeline
    yield pipeline
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


def body(texts=(), urls=(), **settings):
    base = {"summary_sentences": 3, "summary_method": "extractive", "k": None}
    return {"urls": list(urls), "texts": list(texts), "settings": base | settings}


@pytest.mark.parametrize(
    ("base_url", "model", "expected"), [("", "", False), ("http://x", "m", True)]
)
def test_health_llm_flag_follows_config(client, monkeypatch, base_url, model, expected):
    monkeypatch.setenv("LLM_BASE_URL", base_url)
    monkeypatch.setenv("LLM_MODEL", model)
    assert client.get("/api/health").json() == {"status": "ok", "llm": expected}


def test_json_request_passes_input_and_settings_to_the_pipeline(client, fake):
    texts = [pasted(synthetic_rows()[:4])]
    response = client.post(
        "/api/process", json=body(texts, summary_sentences=2, summary_method="llm", k=5)
    )

    assert response.status_code == 200
    assert len(response.json()["articles"]) == 4
    assert fake.calls == [
        dict(urls=[], texts=texts, csv_bytes=None, summary_sentences=2, summary_method="llm", k=5)
    ]


def test_settings_default_when_left_out(client, fake):
    response = client.post("/api/process", json={"texts": [pasted(synthetic_rows()[:3])]})
    assert response.status_code == 200
    call = fake.calls[0]
    assert (call["summary_sentences"], call["summary_method"], call["k"]) == (3, "extractive", None)


def test_multipart_with_csv(client, fake):
    with SYNTHETIC.open("rb") as f:
        response = client.post(
            "/api/process",
            data={"payload": json.dumps(body())},
            files={"csv": ("news.csv", f, "text/csv")},
        )
    assert response.status_code == 200
    assert len(response.json()["articles"]) == 45
    assert fake.calls[0]["csv_bytes"] == SYNTHETIC.read_bytes()


def test_per_article_failures_come_back_in_a_200(client, fake):
    texts = [pasted(synthetic_rows()[:3]) + "\n---\nJudul\nTerlalu pendek."]
    response = client.post("/api/process", json=body(texts))
    assert response.status_code == 200
    assert response.json()["failures"] == [
        {"input_ref": "Pasted article 4", "reason": "Text too short to summarize"}
    ]


def test_blank_inputs_are_dropped_before_the_pipeline(client, fake):
    texts = [pasted(synthetic_rows()[:3]), "   "]
    client.post("/api/process", json=body(texts, urls=["", "  "]))
    assert fake.calls[0]["texts"] == texts[:1]
    assert fake.calls[0]["urls"] == []


def test_more_than_100_articles_is_rejected_before_processing(client, fake):
    texts = [pasted(synthetic_rows() * 3)]  # 135 articles
    response = client.post("/api/process", json=body(texts))
    assert response.status_code == 400
    assert "100" in response.json()["detail"]
    assert fake.calls == []


def test_duplicate_urls_count_once(client, fake):
    urls = [f"https://berita.test/{i}" for i in range(100)]
    response = client.post("/api/process", json=body(urls=urls + urls[:5]))
    assert response.status_code == 200


def test_empty_batch_is_rejected(client, fake):
    response = client.post("/api/process", json=body())
    assert response.status_code == 400
    assert fake.calls == []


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
def test_out_of_range_settings_are_422(client, fake, bad):
    response = client.post("/api/process", json=body([pasted(synthetic_rows()[:3])], **bad))
    assert response.status_code == 422
    assert fake.calls == []


@pytest.mark.parametrize(
    "request_kwargs",
    [
        {"content": b"not json", "headers": {"content-type": "application/json"}},
        {"data": {"payload": "not json"}, "files": {"csv": ("a.csv", b"title,text\n", "text/csv")}},
    ],
)
def test_malformed_json_is_422(client, fake, request_kwargs):
    assert client.post("/api/process", **request_kwargs).status_code == 422


def test_missing_pipeline_is_503(client, monkeypatch):
    monkeypatch.setitem(sys.modules, "core.pipeline", None)  # makes the import fail
    response = client.post("/api/process", json=body([pasted(synthetic_rows()[:3])]))
    assert response.status_code == 503


def test_openapi_describes_request_and_result(client):
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    assert {"ProcessRequest", "RunSettings", "RunResult", "Article", "Health"} <= schemas.keys()
    assert schemas["ProcessRequest"]["properties"]["settings"]["$ref"] == (
        "#/components/schemas/RunSettings"
    )
