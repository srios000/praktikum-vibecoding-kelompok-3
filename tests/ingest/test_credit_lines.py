"""Credit lines inside an article page must not reach the text (issue #29, scenario M07)."""

from core.ingest.url import extract, strip_credits
from tests.conftest import FIX


def test_credit_paragraphs_and_trailing_credits_are_removed():
    html = (FIX / "html" / "artikel_kredit.html").read_text(encoding="utf-8")
    _, text = extract(html)
    for label in ("Penulis", "Editor", "Penyelaras Bahasa", "Baca juga"):
        assert label not in text
    assert text.endswith("warga di sekitar pasar tradisional.")
    assert len(text.split()) >= 40


def test_trailing_credit_with_names_is_removed():
    cleaned = strip_credits("Berita utama hari ini. Penulis: Budi Santoso Editor: Ani Lestari")
    assert cleaned == "Berita utama hari ini."


def test_sentences_that_only_mention_an_editor_are_kept():
    sentence = "Editor surat kabar itu menolak berita tersebut."
    assert strip_credits(sentence) == sentence
