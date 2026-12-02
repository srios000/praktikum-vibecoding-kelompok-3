"""Checks the shape of the failure fixtures against SPEC.md F7 and section 7 (Prompt log No 5)."""

import csv
import json
import re
from pathlib import Path
from urllib.parse import urlparse

FIX = Path(__file__).resolve().parent / "fixtures"
SPEC_REASONS = {
    "Request timed out",
    "Page returned 403 (site blocks scraping)",
    "Page returned 404",
    "No article text found",
    "Text too short to summarize",
    "Missing title",
}
PROPOSED_REASONS = {"Missing text"}


def manifest():
    return json.loads((FIX / "failure_manifest.json").read_text(encoding="utf-8"))


def words(text):
    return len(re.findall(r"\w+", text))


def test_urls_use_reserved_test_domain_only():
    for e in manifest()["url_batch"]:
        assert urlparse(e["input_ref"]).hostname.endswith(".test"), e["id"]


def test_url_batch_mixes_valid_and_failures():
    batch = manifest()["url_batch"]
    ok = [e for e in batch if e["expected"]["outcome"] == "ok"]
    bad = [e for e in batch if e["expected"]["outcome"] == "failure"]
    assert len(ok) >= 2 and len(bad) >= 4


def test_every_url_failure_in_spec_is_covered():
    reasons = {
        e["expected"]["reason"]
        for e in manifest()["url_batch"]
        if e["expected"]["outcome"] == "failure"
    }
    assert {
        "Request timed out",
        "Page returned 403 (site blocks scraping)",
        "Page returned 404",
        "No article text found",
    } <= reasons


def test_reasons_are_known_messages():
    allowed = SPEC_REASONS | PROPOSED_REASONS
    m = manifest()
    entries = [e["expected"] for e in m["url_batch"]] + [
        r["expected"] for c in m["csv"] for r in c["rows"]
    ]
    for ex in entries:
        assert ex["outcome"] == "ok" or ex["reason"] in allowed, ex


def test_mock_html_files_exist_and_valid_articles_have_40_words():
    for e in manifest()["url_batch"]:
        f = e["mock"].get("html_file")
        if f:
            assert (FIX / f).exists(), f
        if e["expected"]["outcome"] == "ok":
            body = re.sub(r"<[^>]+>", " ", (FIX / f).read_text(encoding="utf-8"))
            assert words(body) >= 40, e["id"]


def test_csv_rows_match_manifest_expectations():
    for c in manifest()["csv"]:
        with (FIX / c["file"]).open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) == len(c["rows"]), c["id"]
        for row, exp in zip(rows, c["rows"], strict=True):
            if "text" not in row:
                got = "Missing text"
            elif not (row.get("title") or "").strip():
                got = "Missing title"
            elif not (row["text"] or "").strip():
                got = "Missing text"
            elif words(row["text"]) < 40:
                got = "Text too short to summarize"
            else:
                got = None
            assert got == exp["expected"]["reason"], (c["id"], exp["input_ref"])


def test_csv_fixtures_cover_missing_column_and_empty_text():
    files = {c["id"] for c in manifest()["csv"]}
    assert {"csv-kolom-hilang", "csv-baris-text-kosong"} <= files
