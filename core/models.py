"""Domain types shared by ingest, summarize, cluster, pipeline and the API (SPEC.md 5.1)."""

from dataclasses import dataclass
from typing import Literal


@dataclass
class Article:
    id: str  # stable within a run, e.g. "a7"
    title: str
    text: str
    url: str | None
    source: str | None  # site name or "pasted" / "csv"
    published_at: str | None  # ISO 8601 date if known
    lang: Literal["id", "en", "other"]


@dataclass
class Failure:
    input_ref: str  # the URL, "CSV row 12", or "Pasted article 3"
    reason: str  # readable message shown to the user


@dataclass
class Summary:
    article_id: str
    sentences: list[str]
    method: Literal["extractive", "llm"]
    fell_back: bool  # True if LLM was requested but extractive was used


@dataclass
class Cluster:
    id: int
    label: str  # LLM name, or keywords joined with ", "
    keywords: list[str]  # top 3 c-TF-IDF terms
    article_ids: list[str]


@dataclass
class Point:
    article_id: str
    x: float
    y: float
    cluster_id: int


@dataclass
class RunResult:
    articles: list[Article]
    summaries: list[Summary]
    clusters: list[Cluster]
    points: list[Point]
    failures: list[Failure]
    k: int
    silhouette: float | None
    seconds: float
