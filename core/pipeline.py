"""The whole run: ingest, summarize, cluster. Called by api/main.py (SPEC.md section 4)."""

import time
from dataclasses import replace

from core.cluster import cluster_articles
from core.ingest import fetch_urls, parse_csv, parse_texts
from core.models import RunResult
from core.summarize import summarize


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

    # The LLM option is not built yet, so asking for it falls back to extractive (F8).
    fell_back = summary_method == "llm"
    summaries = [replace(summarize(a, summary_sentences), fell_back=fell_back) for a in articles]
    clusters, points, chosen_k, score = cluster_articles(articles, k)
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
