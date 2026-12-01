"""Extractive summary and the length rule, SPEC.md F2 and section 8.

Rule: at most n sentences (1 to 3) AND at most 25% of the article's words,
but always at least one sentence. Words = whitespace-separated tokens.
"""

import pytest

from tests.conftest import word_count


def long_article(models):
    """A 16-sentence article (about 160 words), so the 25% rule leaves room for 3 sentences."""
    sentences = [
        "Pemerintah Kota Tirtamas meluncurkan program bus listrik untuk mengurangi kemacetan.",
        "Program ini mencakup dua puluh armada baru yang beroperasi di lima koridor utama.",
        "Wali kota menyebut anggaran tahap awal mencapai lima belas miliar rupiah.",
        "Warga menyambut baik rencana tersebut karena tarif tetap terjangkau.",
        "Operator menjanjikan jadwal kedatangan setiap sepuluh menit pada jam sibuk.",
        "Halte lama akan direnovasi agar ramah bagi penyandang disabilitas.",
        "Dinas perhubungan juga menyiapkan aplikasi untuk memantau posisi bus.",
        "Pengamat transportasi menilai program ini perlu didukung jalur khusus.",
        "Tanpa jalur khusus, bus listrik tetap akan terjebak kemacetan yang sama.",
        "Pemerintah kota berjanji menambah jalur khusus pada tahun depan.",
        "Evaluasi program dilakukan setiap enam bulan bersama perwakilan warga.",
        "Jika berhasil, program serupa akan diperluas ke kota sekitar Tirtamas.",
        "Sekolah di sepanjang koridor menyambut baik jadwal yang lebih pasti.",
        "Pedagang kecil berharap halte baru membawa lebih banyak pembeli.",
        "Pengemudi angkot diajak bergabung sebagai pengemudi bus listrik.",
        "Pelatihan pengemudi dimulai bulan depan di terminal pusat kota.",
    ]
    return models.Article(
        id="long1", title="Bus Listrik Tirtamas", text=" ".join(sentences),
        url=None, source="test", published_at=None, lang="id",
    )


def check_rule(article, summary, n):
    total = word_count(article.text)
    used = sum(word_count(s) for s in summary.sentences)
    assert 1 <= len(summary.sentences) <= n
    assert used <= 0.25 * total or len(summary.sentences) == 1, (
        f"{article.id}: {used} of {total} words in {len(summary.sentences)} sentences"
    )


@pytest.mark.parametrize("n", [1, 2, 3])
def test_every_synthetic_summary_follows_the_length_rule(summarize, synthetic_articles, n):
    for article in synthetic_articles:
        check_rule(article, summarize(article, n), n)


@pytest.mark.parametrize("n", [1, 2, 3])
def test_long_article_gets_exactly_n_sentences(summarize, models, n):
    article = long_article(models)
    summary = summarize(article, n)
    check_rule(article, summary, n)
    assert len(summary.sentences) == n


def test_summary_sentences_come_from_the_article_in_order(summarize, models):
    article = long_article(models)
    summary = summarize(article, 3)
    positions = [article.text.find(s.strip()) for s in summary.sentences]
    assert all(p >= 0 for p in positions), "extractive sentences must be copied from the text"
    assert positions == sorted(positions), "sentences must keep their original order"


def test_summary_fields(summarize, synthetic_articles):
    article = synthetic_articles[0]
    summary = summarize(article, 3)
    assert summary.article_id == article.id
    assert summary.method == "extractive"
    assert summary.fell_back is False


def test_same_input_gives_the_same_summary(summarize, synthetic_articles):
    for article in synthetic_articles[:10]:
        assert summarize(article, 2).sentences == summarize(article, 2).sentences


def test_works_for_english_too(summarize, synthetic_articles):
    english = [a for a in synthetic_articles if a.lang == "en"]
    assert english
    for article in english:
        check_rule(article, summarize(article, 3), 3)
