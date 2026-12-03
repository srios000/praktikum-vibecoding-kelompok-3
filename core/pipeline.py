"""The whole run: ingest, summarize, cluster. Called by api/main.py (SPEC.md section 4)."""

import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from core.cluster import cluster_articles
from core.config import get_settings
from core.ingest import fetch_urls, parse_csv, parse_texts
from core.llm import LLMError, is_available, llm_cluster_name, llm_summary
from core.models import Article, Cluster, RunResult, Summary
from core.summarize import summarize

TITLES_PER_CLUSTER = 5


def summarize_all(
    articles: list[Article], n_sentences: int, method: str
) -> tuple[list[Summary], bool]:
    """Summaries in article order, and whether the LLM is still usable afterwards.

    With method "llm", an article whose LLM answer fails or breaks the length rule falls back to
    the extractive summary and is marked `fell_back`. One failed server call stops further calls.
    LLM calls run LLM_CONCURRENCY at a time (1 by default, which keeps them in order).
    """
    wants_llm = method == "llm"
    stop = threading.Event()
    if not (wants_llm and is_available()):
        stop.set()

    def one(article: Article) -> Summary:
        summary = None
        if not stop.is_set():
            try:
                summary = llm_summary(article, n_sentences)
            except LLMError:
                stop.set()
        if summary is None:
            summary = replace(summarize(article, n_sentences), fell_back=wants_llm)
        return summary

    summaries = in_parallel(one, articles, not stop.is_set())
    return summaries, not stop.is_set()


def name_clusters(clusters: list[Cluster], articles: list[Article]) -> None:
    """Replace each label by an LLM name. A failure keeps the keyword label (F4)."""
    by_id = {article.id: article for article in articles}
    stop = threading.Event()

    def one(cluster: Cluster) -> None:
        if stop.is_set():
            return
        members = [by_id[i] for i in cluster.article_ids]
        lang = Counter(a.lang for a in members).most_common(1)[0][0]
        titles = [a.title for a in members[:TITLES_PER_CLUSTER]]
        try:
            name = llm_cluster_name(cluster.keywords, titles, lang)
        except LLMError:
            stop.set()
            return
        if name:
            cluster.label = name

    in_parallel(one, clusters, True)


def in_parallel(work, items: list, uses_llm: bool) -> list:
    """Map in item order; up to LLM_CONCURRENCY at once when the work calls the LLM."""
    workers = max(1, get_settings().llm_concurrency) if uses_llm else 1
    if workers == 1:
        return [work(item) for item in items]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(work, items))


def run(
    urls: list[str] | None = None,
    texts: list[str] | None = None,
    csv_bytes: bytes | None = None,
    summary_sentences: int = 3,
    summary_method: str = "extractive",
    k: int | None = None,
    download=None,
) -> RunResult:
    start = time.perf_counter()
    articles, failures = fetch_urls(urls or [], download=download)
    pasted, pasted_failures = parse_texts("\n---\n".join(texts or []))
    csv_articles, csv_failures = parse_csv(csv_bytes) if csv_bytes else ([], [])
    articles += pasted + csv_articles
    failures += pasted_failures + csv_failures
    articles = [replace(a, id=f"a{i}") for i, a in enumerate(articles, start=1)]

    summaries, llm_usable = summarize_all(articles, summary_sentences, summary_method)
    clusters, points, chosen_k, score = cluster_articles(articles, k)
    if llm_usable:
        name_clusters(clusters, articles)
    return RunResult(
        articles=articles,
        summaries=summaries,
        clusters=clusters,
        points=points,
        failures=failures,
        k=chosen_k,
        silhouette=score,
        seconds=max(time.perf_counter() - start, 1e-6),
    )
