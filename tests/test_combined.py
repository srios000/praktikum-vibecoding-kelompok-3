"""F10: combined summary per cluster (api/combined.py). The LLM is replaced by fakes."""

import pytest

from api import combined
from core.llm import LLMError
from core.models import Article, Cluster, RunResult, Summary
from core.summarize import split_sentences

TEXTS = {
    1: (
        "Garuda Samudra FC juara Piala Nusantara setelah menang 3-1 atas Bintang Timur. "
        "Raka Pradipta mencetak dua gol pada babak kedua. "
        "Pelatih menyebut kemenangan ini buah disiplin bertahan sepanjang musim."
    ),
    2: (
        "Panitia Piala Nusantara menambah 4.500 kursi tribun menjelang final. "
        "Tiket resmi final ludes dalam waktu kurang dari tiga jam. "
        "Penonton diminta datang dua jam sebelum laga dimulai."
    ),
    3: (
        "Harbor Bank cut its lending rate by half a percentage point on Tuesday. "
        "Analysts said the cut aims to support small exporters. "
        "Mortgage rates are expected to fall next month."
    ),
    4: (
        "Exporters welcomed the lower lending rate from Harbor Bank. "
        "Several firms said they would expand production next year. "
        "The trade ministry expects exports to grow by five percent."
    ),
    6: "Harbor Bank menurunkan suku bunga pinjaman setengah poin pada Selasa.",
}


def article(i, lang="id"):
    return Article(f"a{i}", f"Judul {i}", TEXTS[i], None, None, None, lang)


@pytest.fixture
def result():
    articles = [article(1), article(2), article(3, "en"), article(4, "en")]
    summaries = [Summary(a.id, [split_sentences(a.text)[0]], "extractive", False) for a in articles]
    clusters = [
        Cluster(0, "Piala Nusantara", ["piala"], ["a1", "a2"]),
        Cluster(1, "Harbor Bank", ["bank"], ["a3", "a4"]),
    ]
    return RunResult(articles, summaries, clusters, [], [], k=2, silhouette=None, seconds=0.1)


def test_cluster_article_joins_member_texts_in_order(result):
    joined = combined.cluster_article(result.clusters[1], result)
    assert joined.lang == "en"
    assert joined.text.split("\n") == [TEXTS[3], TEXTS[4]]


def test_cluster_article_leaves_out_the_other_language(result):
    result.articles.append(article(6, "id"))
    result.clusters[1].article_ids.append("a6")
    joined = combined.cluster_article(result.clusters[1], result)
    assert joined.lang == "en"
    assert "menurunkan" not in joined.text


def test_cluster_article_word_cap_keeps_whole_articles(result):
    first = len(TEXTS[3].split())
    assert combined.cluster_article(result.clusters[1], result, first).text == TEXTS[3]
    # The first article is kept even when it alone is over the cap.
    assert combined.cluster_article(result.clusters[1], result, 1).text == TEXTS[3]


@pytest.mark.parametrize("n", [1, 2, 3])
def test_extractive_combined_summary_follows_the_length_rule(result, n):
    out = combined.combined_summaries(result, n, "extractive")
    assert [c["cluster_id"] for c in out] == [0, 1]
    for cluster, c in zip(result.clusters, out, strict=True):
        source = combined.cluster_article(cluster, result)
        assert 1 <= len(c["sentences"]) <= n
        assert set(c["sentences"]) <= set(split_sentences(source.text))
        if len(c["sentences"]) > 1:
            assert len(" ".join(c["sentences"]).split()) <= 0.25 * len(source.text.split())
        assert c["method"] == "extractive" and c["fell_back"] is False


def test_llm_mode_uses_llm_summary(result, monkeypatch):
    seen = []

    def fake(a, n):
        seen.append(a.text)
        return Summary(a.id, [f"Ringkasan {a.title}."], "llm", False)

    monkeypatch.setattr(combined, "is_available", lambda: True)
    monkeypatch.setattr(combined, "llm_summary", fake)
    out = combined.combined_summaries(result, 2, "llm")
    assert [c["sentences"] for c in out] == [
        ["Ringkasan Piala Nusantara."],
        ["Ringkasan Harbor Bank."],
    ]
    assert all(c["method"] == "llm" and not c["fell_back"] for c in out)
    assert sorted(seen) == sorted([f"{TEXTS[1]}\n{TEXTS[2]}", f"{TEXTS[3]}\n{TEXTS[4]}"])


def test_llm_failure_falls_back_to_extractive(result, monkeypatch):
    def broken(a, n):
        raise LLMError("down")

    monkeypatch.setattr(combined, "is_available", lambda: True)
    monkeypatch.setattr(combined, "llm_summary", broken)
    out = combined.combined_summaries(result, 2, "llm")
    assert all(c["method"] == "extractive" and c["fell_back"] for c in out)


def test_unreachable_llm_falls_back_without_calls(result, monkeypatch):
    def never(a, n):
        raise AssertionError("no LLM call expected")

    monkeypatch.setattr(combined, "is_available", lambda: False)
    monkeypatch.setattr(combined, "llm_summary", never)
    out = combined.combined_summaries(result, 1, "llm")
    assert all(c["fell_back"] and len(c["sentences"]) == 1 for c in out)


def test_no_clusters_gives_no_combined_summaries(result):
    result.clusters = []
    assert combined.combined_summaries(result, 3, "llm") == []


def test_process_response_has_cluster_summaries(result):
    from fastapi.testclient import TestClient

    from api.main import app, get_pipeline

    app.dependency_overrides[get_pipeline] = lambda: lambda **kwargs: result
    try:
        response = TestClient(app).post("/api/process", json={"texts": ["Judul\nIsi."]})
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    body = response.json()["cluster_summaries"]
    assert [c["cluster_id"] for c in body] == [0, 1]
    assert all(c["sentences"] for c in body)
