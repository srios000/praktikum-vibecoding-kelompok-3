"""F10: one combined summary per cluster.

The input is the full text of the cluster's articles in its majority language, joined in article
order, and the length rule of F2 (n sentences, 25% of the words) applies to that joined text.
The method follows the run: extractive by default, and in LLM mode one call per cluster that falls
back to extractive like F2 does. The LLM gets at most LLM_MAX_WORDS of it, whole articles only,
so the prompt fits the context of a small local model.
"""

import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from typing import Any

from core.llm import LLMError, is_available, llm_summary
from core.models import Article, Cluster, RunResult, Summary
from core.summarize import summarize

LLM_WORKERS = 4  # clusters summarized at once in LLM mode
LLM_MAX_WORDS = 2000


def cluster_article(cluster: Cluster, result: RunResult, max_words: int | None = None) -> Article:
    """The cluster as one article: the texts in its majority language, one per paragraph.

    Articles in the other language are left out, so the combined summary is in one language and
    does not repeat a fact twice when a cluster holds both versions of a story. With max_words,
    articles are added in order while they fit, and the first one always.
    """
    articles = {a.id: a for a in result.articles}
    members = [articles[i] for i in cluster.article_ids if i in articles]
    lang = Counter(a.lang for a in members).most_common(1)[0][0] if members else "other"
    paragraphs: list[str] = []
    words = 0
    for member in members:
        if member.lang != lang:
            continue
        size = len(member.text.split())
        if paragraphs and max_words is not None and words + size > max_words:
            break
        paragraphs.append(member.text)
        words += size
    return Article(
        id=f"c{cluster.id}",
        title=cluster.label,
        text="\n".join(paragraphs),
        url=None,
        source=None,
        published_at=None,
        lang=lang,
    )


def combined_summaries(result: RunResult, n_sentences: int, method: str) -> list[dict[str, Any]]:
    """One summary per cluster, in cluster order. One failed LLM call stops further calls."""
    wants_llm = method == "llm"
    stop = threading.Event()
    if not (wants_llm and result.clusters and is_available()):
        stop.set()

    def one(cluster: Cluster) -> dict[str, Any]:
        summary: Summary | None = None
        if not stop.is_set():
            try:
                summary = llm_summary(cluster_article(cluster, result, LLM_MAX_WORDS), n_sentences)
            except LLMError:
                stop.set()
        if summary is None:
            extractive = summarize(cluster_article(cluster, result), n_sentences)
            summary = replace(extractive, fell_back=wants_llm)
        return {
            "cluster_id": cluster.id,
            "sentences": summary.sentences,
            "method": summary.method,
            "fell_back": summary.fell_back,
        }

    if stop.is_set():
        return [one(cluster) for cluster in result.clusters]
    with ThreadPoolExecutor(max_workers=LLM_WORKERS) as pool:
        return list(pool.map(one, result.clusters))
