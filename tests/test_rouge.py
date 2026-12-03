"""F11: the ROUGE scores in scripts/evaluate_rouge.py, checked on small hand-made cases."""

import json

import pytest

from scripts.evaluate_rouge import Item, evaluate, load, rouge_l, rouge_n, scores, tokens


def test_tokens_are_lowercased_words():
    assert tokens("Harga Beras naik 6 persen, kata BPS.") == [
        "harga", "beras", "naik", "6", "persen", "kata", "bps",
    ]  # fmt: skip


def test_identical_text_scores_one():
    assert scores("Harga beras naik.", "harga beras naik") == {
        "rouge1": 1.0,
        "rouge2": 1.0,
        "rougeL": 1.0,
    }


def test_no_shared_word_scores_zero():
    zero = {"rouge1": 0.0, "rouge2": 0.0, "rougeL": 0.0}
    assert scores("hujan deras", "harga beras naik") == zero


def test_rouge_values_by_hand():
    cand = "kucing duduk di atas tikar".split()
    ref = "kucing itu duduk di tikar".split()
    # unigrams: 4 shared of 5 and 5 -> F1 0.8
    assert rouge_n(cand, ref, 1) == pytest.approx(0.8)
    # bigrams: "duduk di" only, 1 of 4 and 4 -> F1 0.25
    assert rouge_n(cand, ref, 2) == pytest.approx(0.25)
    # LCS "kucing duduk di tikar" = 4 -> F1 0.8
    assert rouge_l(cand, ref) == pytest.approx(0.8)


def test_load_reads_both_indosum_layouts(tmp_path):
    path = tmp_path / "fold.jsonl"
    rows = [
        {"paragraph": "Kalimat satu. Kalimat dua.", "summary": "Kalimat satu."},
        {"paragraphs": [[["Kalimat", "tiga", "."]]], "summary": [["Kalimat", "tiga", "."]]},
        {"paragraph": "", "summary": "kosong dilewati"},
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    items = load(path, limit=10)
    assert [(i.text, i.reference) for i in items] == [
        ("Kalimat satu. Kalimat dua.", "Kalimat satu."),
        ("Kalimat tiga .", "Kalimat tiga ."),
    ]


def test_lead_baseline_matches_a_lead_reference():
    text = "Gempa mengguncang Italia. Sepuluh orang tewas. Tim SAR masih mencari korban."
    result = evaluate([Item(text, "Gempa mengguncang Italia.")], "lead", 1)
    assert result["rouge1"] == pytest.approx(1.0)
    assert result["fell_back"] == 0
