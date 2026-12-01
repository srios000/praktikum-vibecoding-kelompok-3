"""Shared fixtures for the acceptance tests.

The tests are written from SPEC.md before the code exists (test-first). Each test asks for
the function it needs through a fixture below. If the module or function does not exist yet,
the test is SKIPPED with a message, not failed, so `pytest` stays green while the team builds.

Function contract (also in tests/SKENARIO_UJI.md section 1). If the team picks a different
name, change it in CONTRACT here, in one place:

    core.models                      Article, Failure, Summary, Cluster, Point, RunResult
    core.ingest.parse_texts(raw: str) -> (list[Article], list[Failure])
    core.ingest.parse_csv(data: bytes) -> (list[Article], list[Failure])
    core.ingest.fetch_urls(urls: list[str], download=...) -> (list[Article], list[Failure])
        download(url: str, timeout: float) -> (status_code: int, html: str)
        raises the built-in TimeoutError on a timeout. Tests pass a fake download,
        so no test touches the network.
    core.summarize.split_sentences(text: str) -> list[str]
    core.summarize.summarize(article: Article, n_sentences: int) -> Summary   (extractive)
    core.cluster.cluster_articles(articles: list[Article], k: int | None = None)
        -> (list[Cluster], list[Point], k: int, silhouette: float | None)
    core.pipeline.run(urls=[], texts=[], csv_bytes=None, summary_sentences=3,
                      summary_method="extractive", k=None, download=None) -> RunResult
"""

import csv
import importlib
import io
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
SYNTHETIC = ROOT / "data" / "synthetic" / "news_synthetic_45.csv"

CONTRACT = {
    "parse_texts": ("core.ingest", "parse_texts"),
    "parse_csv": ("core.ingest", "parse_csv"),
    "fetch_urls": ("core.ingest", "fetch_urls"),
    "split_sentences": ("core.summarize", "split_sentences"),
    "summarize": ("core.summarize", "summarize"),
    "cluster_articles": ("core.cluster", "cluster_articles"),
    "run_pipeline": ("core.pipeline", "run"),
}


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "slow: needs the embedding model (downloaded once, then cached)"
    )


def need(name):
    module_name, attr = CONTRACT[name]
    try:
        module = importlib.import_module(module_name)
    except ImportError as e:
        pytest.skip(f"belum ada: {module_name} ({e})")
    if not hasattr(module, attr):
        pytest.skip(f"belum ada: {module_name}.{attr}")
    return getattr(module, attr)


@pytest.fixture
def models():
    try:
        return importlib.import_module("core.models")
    except ImportError:
        pytest.skip("belum ada: core.models")


@pytest.fixture
def parse_texts():
    return need("parse_texts")


@pytest.fixture
def parse_csv():
    return need("parse_csv")


@pytest.fixture
def fetch_urls():
    return need("fetch_urls")


@pytest.fixture
def split_sentences():
    return need("split_sentences")


@pytest.fixture
def summarize():
    return need("summarize")


@pytest.fixture
def cluster_articles():
    return need("cluster_articles")


@pytest.fixture
def run_pipeline():
    return need("run_pipeline")


# ---------- shared data helpers ----------


def word_count(text: str) -> int:
    """Words are whitespace-separated tokens, the same rule the 25% check uses."""
    return len(text.split())


def synthetic_rows() -> list[dict]:
    with SYNTHETIC.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture
def synthetic_csv_bytes() -> bytes:
    return SYNTHETIC.read_bytes()


@pytest.fixture
def synthetic_articles(models):
    """The 45 synthetic articles as core.models.Article, with ids a1..a45."""
    return [
        models.Article(
            id=f"a{i}",
            title=r["title"],
            text=r["text"],
            url=r["url"] or None,
            source=r["source"] or None,
            published_at=r["published_at"] or None,
            lang=r["lang"],
        )
        for i, r in enumerate(synthetic_rows(), start=1)
    ]


@pytest.fixture
def synthetic_topics() -> dict[str, str]:
    """article id -> intended topic, matching synthetic_articles."""
    return {f"a{i}": r["topic"] for i, r in enumerate(synthetic_rows(), start=1)}


@pytest.fixture
def synthetic_pairs() -> list[tuple[str, str]]:
    """(id, id) of each Indonesian/English pair about the same story."""
    by_pair: dict[str, list[str]] = {}
    for i, r in enumerate(synthetic_rows(), start=1):
        if r["pair_id"]:
            by_pair.setdefault(r["pair_id"], []).append(f"a{i}")
    return [tuple(ids) for ids in by_pair.values() if len(ids) == 2]


def pasted(rows: list[dict]) -> str:
    """Rows as the pasted-text box expects: title on the first line, articles split by ---."""
    return "\n---\n".join(f"{r['title']}\n{r['text']}" for r in rows)


def csv_bytes(rows: list[dict], columns: list[str]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")
