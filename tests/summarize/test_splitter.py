"""Sentence splitter, SPEC.md F2: abbreviations and decimals in Indonesian and English."""

import pytest

CASES = [
    # (text, expected number of sentences)
    ("Dr. Andi tiba di Tirtamas pukul 10.30. Ia langsung memimpin rapat.", 2),
    ("dr. Rina memeriksa pasien di ruang IGD. Kondisinya stabil.", 2),
    ("Harga beras naik menjadi Rp. 2,5 juta per ton. Warga mengeluh.", 2),
    ("Inflasi tercatat 3.14 persen bulan ini. Angka itu turun dari bulan lalu.", 2),
    ("Aturan itu ada di Pasal No. 12 undang-undang. Aturan berlaku besok.", 2),
    ("Prof. Sari dan Ir. Budi hadir. Keduanya memberi sambutan.", 2),
    ("The U.S. economy grew 2.5% last year. Analysts were surprised.", 2),
    ("Mr. Smith met Mrs. Jones at 9 a.m. on Monday. They signed the deal.", 2),
    ("Apakah ini benar? Ya, benar! Semua peserta setuju.", 3),
    ("Is it true? Yes! Everyone agreed.", 3),
    ("Kalimat tanpa titik di akhir", 1),
]


@pytest.mark.parametrize("text, expected", CASES)
def test_sentence_count(split_sentences, text, expected):
    sentences = split_sentences(text)
    assert len(sentences) == expected, sentences


@pytest.mark.parametrize("text, _", CASES)
def test_no_text_is_lost_or_changed(split_sentences, text, _):
    joined = " ".join(split_sentences(text))
    assert joined.split() == text.split()


def test_empty_text_gives_no_sentences(split_sentences):
    assert split_sentences("") == []
    assert split_sentences("   \n ") == []


def test_newlines_also_end_paragraphs(split_sentences):
    text = "Paragraf pertama selesai.\n\nParagraf kedua juga selesai."
    assert len(split_sentences(text)) == 2


def test_no_empty_sentences(split_sentences):
    assert all(s.strip() for s in split_sentences("Satu.  Dua.   Tiga!  "))
