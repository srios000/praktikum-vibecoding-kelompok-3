"""Checks the synthetic news CSV against SPEC.md section 7 (Prompt log No 3)."""

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "synthetic" / "news_synthetic_45.csv"
REQUIRED = ["title", "text", "url", "source", "published_at", "topic", "lang"]
REAL_ENTITIES = [
    "Bank Indonesia", "Kementerian Kesehatan RI", "Kemenkes", "Timnas", "Persija",
    "Jakarta", "Bandung", "Surabaya", "Vietnam", "Jokowi", "Prabowo", "Google", "OpenAI",
]


def load():
    with DATA.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def words(text):
    return re.findall(r"\w+", text)


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"])", text.strip()) if s]


def test_schema_and_count():
    rows = load()
    assert len(rows) == 45
    assert all(c in rows[0] for c in REQUIRED)


def test_every_text_has_at_least_40_words():
    assert all(len(words(r["text"])) >= 40 for r in load())


def test_source_and_dates():
    for r in load():
        assert r["source"] == "synthetic"
        assert re.fullmatch(r"2026-11-\d{2}", r["published_at"])


def test_language_mix():
    langs = Counter(r["lang"] for r in load())
    assert langs["id"] >= 20 and langs["en"] >= 15


def test_at_least_three_topics_with_enough_articles():
    topics = Counter(r["topic"] for r in load())
    assert len([t for t, n in topics.items() if n >= 6]) >= 3


def test_pairs_are_one_id_and_one_en_on_same_topic():
    pairs = defaultdict(list)
    for r in load():
        if r["pair_id"]:
            pairs[r["pair_id"]].append(r)
    assert len(pairs) >= 9
    for pid, items in pairs.items():
        assert sorted(i["lang"] for i in items) == ["en", "id"], pid
        assert len({i["topic"] for i in items}) == 1, pid


def test_no_real_entities():
    blob = " ".join(r["title"] + " " + r["text"] for r in load())
    assert [e for e in REAL_ENTITIES if e in blob] == []


def test_length_is_varied_and_sentences_in_range():
    rows = load()
    lengths = [len(words(r["text"])) for r in rows]
    assert max(lengths) - min(lengths) >= 20
    assert all(3 <= len(sentences(r["text"])) <= 6 for r in rows)


def test_edge_cases_present():
    blob = " ".join(r["text"] for r in load())
    assert re.search(r"\bdr\.|\bDr\.|\bProf\.", blob)
    assert re.search(r"\d,\d", blob) and re.search(r"\d\.\d", blob)
    assert "Rp" in blob and "U.S." in blob
