"""Extractive summary: pick the best sentences under the length rule (SPEC.md F2)."""

import re
from collections import Counter

from core.ingest.lang import EN_WORDS, ID_WORDS
from core.models import Article, Summary
from core.summarize.splitter import split_sentences

STOP_WORDS = ID_WORDS | EN_WORDS
MAX_SHARE = 0.25
LEAD_BONUS = 0.5


def tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"\w+", text.lower()) if len(w) > 2 and w not in STOP_WORDS]


def summarize(article: Article, n_sentences: int) -> Summary:
    sentences = split_sentences(article.text)
    frequency = Counter(tokens(article.text))

    def score(index: int) -> float:
        words = tokens(sentences[index])
        value = sum(frequency[w] for w in words) / max(len(words), 1)
        return value + (LEAD_BONUS if index == 0 else 0)

    ranked = sorted(range(len(sentences)), key=lambda i: (-score(i), i))
    budget = MAX_SHARE * len(article.text.split())
    chosen: list[int] = []
    used = 0
    for index in ranked:
        size = len(sentences[index].split())
        if not chosen or (len(chosen) < n_sentences and used + size <= budget):
            chosen.append(index)
            used += size
    return Summary(
        article_id=article.id,
        sentences=[sentences[i] for i in sorted(chosen)],
        method="extractive",
        fell_back=False,
    )
