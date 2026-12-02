"""LLM client, SPEC.md F8 and section 6. A tiny local HTTP server stands in for Ollama."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from core.llm import LLMError, chat, is_available, llm_cluster_name, llm_summary
from core.models import Article
from core.pipeline import run

ARTICLE_TEXT = (
    "Pemerintah kota meluncurkan program bantuan baru untuk pelaku usaha kecil pada hari Senin. "
    "Anggaran mencapai tiga miliar rupiah dan disalurkan bertahap kepada seribu pelaku usaha. "
    "Wali kota berharap program ini memperkuat ekonomi lokal dan membuka lapangan kerja baru. "
    "Pendaftaran dibuka mulai pekan depan di kantor kecamatan terdekat."
)
ARTICLE_TEXT = ARTICLE_TEXT + " " + ARTICLE_TEXT.replace("kota", "daerah")  # 94 words, budget 23
TOO_LONG = (
    "Pemerintah kota meluncurkan program bantuan baru untuk pelaku usaha kecil di seluruh wilayah. "
    "Anggaran besar disalurkan bertahap kepada seribu pelaku usaha lewat kantor kecamatan."
)


class Stub:
    """Answers /chat/completions with `answer(prompt)` and records each request body."""

    def __init__(self, answer, reject_reasoning=False):
        self.requests = []
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.reply(200, {"data": [{"id": "stub"}]})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                stub.requests.append(body)
                if reject_reasoning and "reasoning_effort" in body:
                    return self.reply(400, {"error": "unknown field"})
                content = answer(body["messages"][0]["content"])
                self.reply(200, {"choices": [{"message": {"content": content}}]})

            def reply(self, status, payload):
                data = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def serve(monkeypatch):
    stubs = []

    def start(answer, **options):
        stub = Stub(answer, **options)
        stubs.append(stub)
        monkeypatch.setenv("LLM_BASE_URL", stub.url)
        monkeypatch.setenv("LLM_MODEL", "stub-model")
        return stub

    yield start
    for stub in stubs:
        stub.close()


@pytest.fixture
def article():
    return Article("a1", "Bantuan Usaha", ARTICLE_TEXT, None, "test", None, "id")


def test_not_configured_means_unavailable_and_chat_fails(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "")
    monkeypatch.setenv("LLM_MODEL", "")
    assert is_available() is False
    with pytest.raises(LLMError):
        chat("hi", max_tokens=5)


def test_available_when_the_server_lists_models(serve):
    serve(lambda prompt: "ok")
    assert is_available() is True


def test_unreachable_server_is_unavailable_and_raises(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:1/v1")
    monkeypatch.setenv("LLM_MODEL", "stub-model")
    assert is_available() is False
    with pytest.raises(LLMError):
        chat("hi", max_tokens=5)


def test_request_is_deterministic_and_switches_thinking_off(serve):
    stub = serve(lambda prompt: "  <think>hmm</think> **Halo dunia**\n")
    assert chat("hi", max_tokens=7) == "Halo dunia"
    body = stub.requests[0]
    assert body["model"] == "stub-model"
    assert body["temperature"] == 0 and body["seed"] == 0 and body["max_tokens"] == 7
    assert body["reasoning_effort"] == "none"


def test_server_that_rejects_the_thinking_field_gets_a_second_try(serve):
    stub = serve(lambda prompt: "jawaban", reject_reasoning=True)
    assert chat("hi", max_tokens=5) == "jawaban"
    assert len(stub.requests) == 2 and "reasoning_effort" not in stub.requests[1]


def test_summary_uses_the_article_language_and_a_word_budget(serve, article):
    stub = serve(lambda prompt: "Kota meluncurkan program bantuan untuk usaha kecil.")
    summary = llm_summary(article, 3)
    assert summary is not None
    assert summary.method == "llm" and summary.fell_back is False
    assert summary.sentences == ["Kota meluncurkan program bantuan untuk usaha kecil."]
    prompt = stub.requests[0]["messages"][0]["content"]
    assert "Write the summary in Indonesian." in prompt
    total = len(ARTICLE_TEXT.split())
    assert f"at most {int(0.25 * total)} words" in prompt
    assert ARTICLE_TEXT in prompt


def test_summary_that_breaks_the_length_rule_is_rejected(serve, article):
    serve(lambda prompt: TOO_LONG)
    assert llm_summary(article, 3) is None


def test_empty_or_too_long_answers_are_rejected(serve, article):
    answers = iter(["", "Satu. Dua. Tiga. Empat."])
    serve(lambda prompt: next(answers))
    assert llm_summary(article, 3) is None
    assert llm_summary(article, 3) is None


def test_cluster_name_is_two_to_four_words(serve):
    answers = iter(["Bantuan Usaha Kecil.", "Satu", "Nama yang terlalu panjang untuk klaster"])
    stub = serve(lambda prompt: next(answers))
    assert llm_cluster_name(["bantuan", "usaha"], ["Judul satu", "Judul dua"], "id") == (
        "Bantuan Usaha Kecil"
    )
    assert llm_cluster_name(["a"], ["b"], "id") is None
    assert llm_cluster_name(["a"], ["b"], "id") is None
    prompt = stub.requests[0]["messages"][0]["content"]
    assert "2 to 4 words in Indonesian" in prompt
    assert "Keywords: bantuan, usaha" in prompt and "Headlines: Judul satu; Judul dua" in prompt


PASTED = [
    "Bantuan Usaha\n"
    + ARTICLE_TEXT
    + "\n---\nBantuan Kedua\n"
    + ARTICLE_TEXT.replace("kota", "desa")
]


def test_pipeline_uses_the_llm_when_asked_and_available(serve):
    serve(lambda prompt: "Program bantuan untuk usaha kecil diluncurkan.")
    result = run(texts=PASTED, summary_method="llm")
    assert [s.method for s in result.summaries] == ["llm", "llm"]
    assert [s.fell_back for s in result.summaries] == [False, False]
    assert result.clusters == []


def test_pipeline_falls_back_per_article_when_the_answer_breaks_the_rule(serve):
    serve(lambda prompt: TOO_LONG)
    result = run(texts=PASTED, summary_method="llm")
    assert [s.method for s in result.summaries] == ["extractive", "extractive"]
    assert [s.fell_back for s in result.summaries] == [True, True]


def test_pipeline_stops_calling_a_broken_server(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:1/v1")
    monkeypatch.setenv("LLM_MODEL", "stub-model")
    result = run(texts=PASTED, summary_method="llm")
    assert [s.method for s in result.summaries] == ["extractive", "extractive"]
    assert all(s.fell_back for s in result.summaries)


def test_default_method_never_calls_the_server(serve):
    stub = serve(lambda prompt: "tidak dipakai")
    result = run(texts=PASTED)
    assert stub.requests == []
    assert [s.fell_back for s in result.summaries] == [False, False]


@pytest.mark.slow
def test_cluster_names_replace_labels_and_keywords_stay(serve, synthetic_csv_bytes):
    def answer(prompt):
        if "name a group of news articles" in prompt:
            return "Nama Uji Klaster"
        return "Ringkasan uji satu kalimat."

    serve(answer)
    result = run(csv_bytes=synthetic_csv_bytes, summary_method="llm")
    assert len(result.clusters) >= 3
    assert all(c.label == "Nama Uji Klaster" for c in result.clusters)
    assert all(len(c.keywords) == 3 for c in result.clusters)
    assert all(s.method == "llm" for s in result.summaries)
