"""Request and response models for the HTTP API (SPEC.md 5.2 and 5.4).

The response models mirror the dataclasses in core/models.py, so the OpenAPI schema
describes the full result and the frontend types can be generated from it.
"""

from typing import Literal

from pydantic import BaseModel, Field

MAX_ARTICLES = 100


class RunSettings(BaseModel):
    summary_sentences: int = Field(3, ge=1, le=3)
    summary_method: Literal["extractive", "llm"] = "extractive"
    k: int | None = Field(None, ge=3, le=8)  # None = auto


class ProcessRequest(BaseModel):
    urls: list[str] = Field(default_factory=list)
    texts: list[str] = Field(default_factory=list)
    settings: RunSettings = Field(default_factory=RunSettings)


class Health(BaseModel):
    status: Literal["ok"]
    llm: bool


class Article(BaseModel):
    id: str
    title: str
    text: str
    url: str | None
    source: str | None
    published_at: str | None
    lang: Literal["id", "en", "other"]


class Failure(BaseModel):
    input_ref: str
    reason: str


class Summary(BaseModel):
    article_id: str
    sentences: list[str]
    method: Literal["extractive", "llm"]
    fell_back: bool


class Cluster(BaseModel):
    id: int
    label: str
    keywords: list[str]
    article_ids: list[str]


class ClusterSummary(BaseModel):
    """F10: a combined summary of one cluster, made from the texts of its articles."""

    cluster_id: int
    sentences: list[str]
    method: Literal["extractive", "llm"]
    fell_back: bool


class Point(BaseModel):
    article_id: str
    x: float
    y: float
    cluster_id: int


class RunResult(BaseModel):
    articles: list[Article]
    summaries: list[Summary]
    clusters: list[Cluster]
    cluster_summaries: list[ClusterSummary]  # added by the API, not by core.pipeline
    points: list[Point]
    failures: list[Failure]
    k: int
    silhouette: float | None
    seconds: float
