"""Whole pipeline, SPEC.md section 3, 4 and the acceptance criteria in section 8."""

import pytest

from tests.conftest import csv_bytes, pasted, synthetic_rows, word_count

pytestmark = pytest.mark.slow


def test_batch_of_45_articles_in_one_run(run_pipeline, synthetic_csv_bytes):
    result = run_pipeline(csv_bytes=synthetic_csv_bytes)

    assert len(result.articles) == 45
    assert len(result.summaries) == 45
    assert result.failures == []
    assert len(result.clusters) >= 3
    assert len(result.points) == 45
    assert result.seconds > 0
    print(f"\n45 articles took {result.seconds:.1f} s")  # visible with pytest -s


def test_45_articles_finish_within_two_minutes(run_pipeline, synthetic_csv_bytes):
    result = run_pipeline(csv_bytes=synthetic_csv_bytes)
    assert result.seconds < 120, f"{result.seconds:.1f} s is too slow for a live demo"


def test_every_summary_follows_the_length_rule(run_pipeline, synthetic_csv_bytes):
    for n in (1, 3):
        result = run_pipeline(csv_bytes=synthetic_csv_bytes, summary_sentences=n)
        text_of = {a.id: a.text for a in result.articles}
        for s in result.summaries:
            used = sum(word_count(x) for x in s.sentences)
            assert 1 <= len(s.sentences) <= n
            assert used <= 0.25 * word_count(text_of[s.article_id]) or len(s.sentences) == 1


def test_inputs_can_be_combined_and_one_failure_never_stops_the_batch(run_pipeline):
    rows = synthetic_rows()
    short = "\n---\nJudul Pendek\nTerlalu pendek.\n---\n"
    texts = [pasted(rows[:10]) + short + pasted(rows[10:20])]
    data = csv_bytes(rows[20:30] + [{"title": "Tanpa Isi", "text": ""}], ["title", "text"])

    result = run_pipeline(texts=texts, csv_bytes=data)

    assert len(result.articles) == 30
    refs = {f.input_ref: f.reason for f in result.failures}
    assert refs == {
        "Pasted article 11": "Text too short to summarize",
        "CSV row 11": "Missing text",
    }
    assert len(result.clusters) >= 3


def test_failed_url_shows_a_clear_error_and_the_rest_finish(run_pipeline, synthetic_csv_bytes):
    def download(url, timeout=10):
        return 404, ""

    result = run_pipeline(
        urls=["https://berita-d.test/artikel/hilang"],
        csv_bytes=synthetic_csv_bytes,
        download=download,
    )
    assert len(result.articles) == 45
    assert [(f.input_ref, f.reason) for f in result.failures] == [
        ("https://berita-d.test/artikel/hilang", "Page returned 404")
    ]


def test_fewer_than_three_articles_gives_summaries_only(run_pipeline):
    result = run_pipeline(texts=[pasted(synthetic_rows()[:2])])
    assert len(result.summaries) == 2
    assert result.clusters == []
    assert result.points == []


def test_same_input_and_settings_give_the_same_result(run_pipeline, synthetic_csv_bytes):
    a = run_pipeline(csv_bytes=synthetic_csv_bytes)
    b = run_pipeline(csv_bytes=synthetic_csv_bytes)
    # Compare by title: article ids only have to be stable within one run.
    def groups(result):
        title = {x.id: x.title for x in result.articles}
        return [(c.label, sorted(title[i] for i in c.article_ids)) for c in result.clusters]

    assert groups(a) == groups(b)
    assert [s.sentences for s in a.summaries] == [s.sentences for s in b.summaries]


def test_without_llm_server_llm_mode_falls_back_to_extractive(run_pipeline, monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "")
    monkeypatch.setenv("LLM_MODEL", "")
    result = run_pipeline(texts=[pasted(synthetic_rows()[:5])], summary_method="llm")

    assert len(result.summaries) == 5
    assert all(s.method == "extractive" and s.fell_back for s in result.summaries)
    assert all(c.label == ", ".join(c.keywords) for c in result.clusters)
