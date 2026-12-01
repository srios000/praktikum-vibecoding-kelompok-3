"""CSV input, SPEC.md F1, F7 and section 5.3. Uses the fixtures from Prompt log No 5."""

import json

import pytest

from tests.conftest import FIX, csv_bytes, synthetic_rows


def manifest_cases():
    manifest = json.loads((FIX / "failure_manifest.json").read_text(encoding="utf-8"))
    return [(case["file"], case["rows"]) for case in manifest["csv"]]


def test_synthetic_csv_loads_all_45(parse_csv, synthetic_csv_bytes):
    articles, failures = parse_csv(synthetic_csv_bytes)
    assert failures == []
    assert len(articles) == 45
    assert len({a.id for a in articles}) == 45


def test_optional_columns_are_kept(parse_csv, synthetic_csv_bytes):
    articles, _ = parse_csv(synthetic_csv_bytes)
    first = synthetic_rows()[0]
    assert articles[0].title == first["title"]
    assert articles[0].published_at == first["published_at"]
    assert articles[0].source == first["source"]


def test_language_matches_the_label_in_the_synthetic_set(parse_csv, synthetic_csv_bytes):
    articles, _ = parse_csv(synthetic_csv_bytes)
    labels = [r["lang"] for r in synthetic_rows()]
    correct = sum(a.lang == lang for a, lang in zip(articles, labels, strict=True))
    assert correct >= 43, f"language detection right on only {correct} of 45"


@pytest.mark.parametrize("file_name, expected_rows", manifest_cases())
def test_failure_fixtures_give_the_expected_reasons(parse_csv, file_name, expected_rows):
    articles, failures = parse_csv((FIX / file_name).read_bytes())

    expected_fail = {
        r["input_ref"]: r["expected"]["reason"]
        for r in expected_rows
        if r["expected"]["outcome"] == "failure"
    }
    expected_ok = [r for r in expected_rows if r["expected"]["outcome"] == "ok"]

    assert {f.input_ref: f.reason for f in failures} == expected_fail
    assert len(articles) == len(expected_ok)


def test_extra_columns_are_ignored(parse_csv):
    rows = synthetic_rows()[:3]
    data = csv_bytes(rows, ["title", "text", "topic", "pair_id", "kolom_aneh"])
    articles, failures = parse_csv(data)
    assert failures == [] and len(articles) == 3


def test_utf8_with_bom_from_excel_still_works(parse_csv):
    data = csv_bytes(synthetic_rows()[:3], ["title", "text"])
    articles, failures = parse_csv(b"\xef\xbb\xbf" + data)
    assert failures == [] and len(articles) == 3


def test_empty_file_does_not_crash(parse_csv):
    articles, failures = parse_csv(b"")
    assert articles == []
    assert len(failures) >= 1


def test_header_only_gives_no_articles(parse_csv):
    articles, failures = parse_csv(b"title,text,url,source,published_at\n")
    assert articles == [] and failures == []
