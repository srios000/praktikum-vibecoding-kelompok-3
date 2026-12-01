"""Pasted text input, SPEC.md F1 and F7."""

from tests.conftest import pasted, synthetic_rows, word_count


def test_articles_split_on_dashes_and_title_is_first_line(parse_texts):
    rows = synthetic_rows()[:3]
    articles, failures = parse_texts(pasted(rows))

    assert failures == []
    assert [a.title for a in articles] == [r["title"] for r in rows]
    assert all(a.text.strip() == r["text"].strip() for a, r in zip(articles, rows, strict=True))


def test_pasted_articles_have_source_and_unique_ids(parse_texts):
    articles, _ = parse_texts(pasted(synthetic_rows()[:5]))

    assert all(a.source == "pasted" for a in articles)
    assert all(a.url is None for a in articles)
    assert len({a.id for a in articles}) == len(articles)


def test_short_article_is_a_failure_and_the_rest_continue(parse_texts):
    rows = synthetic_rows()[:2]
    raw = pasted(rows[:1]) + "\n---\nJudul Pendek\nPemerintah mengumumkan program baru.\n---\n"
    raw += pasted(rows[1:2])

    articles, failures = parse_texts(raw)

    assert len(articles) == 2
    assert len(failures) == 1
    assert failures[0].input_ref == "Pasted article 2"
    assert failures[0].reason == "Text too short to summarize"


def test_forty_words_is_the_minimum(parse_texts):
    exactly_40 = " ".join(["kata"] * 39) + " akhir."
    assert word_count(exactly_40) == 40
    articles, failures = parse_texts("Judul Empat Puluh\n" + exactly_40)
    assert len(articles) == 1 and failures == []


def test_empty_box_gives_nothing(parse_texts):
    assert parse_texts("") == ([], [])
    assert parse_texts("   \n  ") == ([], [])


def test_language_is_detected(parse_texts):
    rows = synthetic_rows()
    sample = [r for r in rows if r["lang"] == "id"][:3] + [r for r in rows if r["lang"] == "en"][:3]
    articles, _ = parse_texts(pasted(sample))
    assert [a.lang for a in articles] == [r["lang"] for r in sample]
