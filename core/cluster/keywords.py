"""Cluster keywords with c-TF-IDF: terms that are frequent in one cluster and rare in the rest."""

import re

import numpy as np

from core.ingest.lang import EN_WORDS, ID_WORDS
from core.models import Article

STOP_WORDS = (
    ID_WORDS
    | EN_WORDS
    | {
        "ke",
        "adalah",
        "were",
        "by",
        "at",
        "a",
        "an",
        "tidak",
        "juga",
        "lebih",
        "dapat",
        "sebesar",
        "saat",
        "bisa",
        "baru",
        "hari",
        "tahun",
        "kota",
        "percent",
        "persen",
        "said",
        "year",
    }
)


def tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"[^\W\d_]{3,}", text.lower()) if w not in STOP_WORDS]


def top_keywords(
    articles: list[Article], groups: list[list[int]], count: int = 3
) -> list[list[str]]:
    """The `count` best terms per group, without repeating a term across groups."""
    counts = [{} for _ in groups]
    for g, members in enumerate(groups):
        for i in members:
            for word in tokenize(articles[i].title + " " + articles[i].text):
                counts[g][word] = counts[g].get(word, 0) + 1
    vocab = sorted({w for c in counts for w in c})
    matrix = np.array([[c.get(w, 0) for w in vocab] for c in counts], dtype=float)
    tf = matrix / np.maximum(matrix.sum(axis=1, keepdims=True), 1)
    idf = np.log(1 + matrix.sum() / np.maximum(matrix.sum(axis=0), 1))
    scores = tf * idf

    used: set[str] = set()
    result = []
    for g in range(len(groups)):
        best = [vocab[j] for j in np.argsort(-scores[g], kind="stable") if vocab[j] not in used]
        chosen = best[:count]
        used.update(chosen)
        result.append(chosen)
    return result
