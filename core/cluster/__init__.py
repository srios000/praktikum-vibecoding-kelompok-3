"""Clustering: embeddings, agglomerative clusters, c-TF-IDF labels and a 2D map."""

import re
from collections import Counter

import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score

from core.cluster.embed import embed
from core.cluster.keywords import top_keywords
from core.models import Article, Cluster, Point

MIN_K = 3
MAX_K = 8
COMMON_SHARE = 0.1  # words in more than 10% of the batch describe the batch, not a topic
MIN_BATCH_FOR_FILTER = 20


def prepare_texts(articles: list[Article]) -> list[str]:
    """Title and body per article, minus words that appear across much of the batch.

    A place or agency named in many stories (a corpus-specific stop word) pulls unrelated
    articles together in embedding space. Small batches are left as they are.
    """
    docs = [a.title + ". " + a.text for a in articles]
    if len(docs) < MIN_BATCH_FOR_FILTER:
        return docs
    seen = [set(re.findall(r"[^\W\d_]{3,}", d.lower())) for d in docs]
    freq = Counter(w for words in seen for w in words)
    limit = COMMON_SHARE * len(docs)
    return [
        " ".join(w for w in d.split() if freq.get(re.sub(r"\W", "", w.lower()), 0) <= limit)
        for d in docs
    ]


def group(vectors: np.ndarray, k: int) -> np.ndarray:
    model = AgglomerativeClustering(n_clusters=k, metric="cosine", linkage="average")
    return model.fit_predict(vectors)


def silhouette(vectors: np.ndarray, labels: np.ndarray) -> float | None:
    if 2 <= len(set(labels)) <= len(labels) - 1:
        return float(silhouette_score(vectors, labels, metric="cosine"))
    return None


def choose_k(vectors: np.ndarray, k: int | None) -> int:
    n = len(vectors)
    if k is not None:
        return max(2, min(k, n))
    candidates = range(MIN_K, min(MAX_K, n - 1) + 1)
    if not candidates:
        return min(MIN_K, n)
    scored = [(silhouette(vectors, group(vectors, c)) or -1.0, -c, c) for c in candidates]
    return max(scored)[2]


def cluster_articles(
    articles: list[Article], k: int | None = None
) -> tuple[list[Cluster], list[Point], int, float | None]:
    if len(articles) < MIN_K:
        return [], [], 0, None
    vectors = embed(prepare_texts(articles))
    k = choose_k(vectors, k)
    labels = group(vectors, k)

    # Number clusters by the first article they contain, so the output is stable.
    order = sorted(set(labels), key=lambda c: int(np.argmax(labels == c)))
    new_id = {old: new for new, old in enumerate(order)}
    members = [[i for i in range(len(articles)) if labels[i] == old] for old in order]
    words = top_keywords(articles, members)
    clusters = [
        Cluster(
            id=g,
            label=", ".join(words[g]),
            keywords=words[g],
            article_ids=[articles[i].id for i in members[g]],
        )
        for g in range(len(order))
    ]
    xy = PCA(n_components=2, svd_solver="full", random_state=0).fit_transform(vectors)
    points = [
        Point(article_id=a.id, x=float(xy[i][0]), y=float(xy[i][1]), cluster_id=new_id[labels[i]])
        for i, a in enumerate(articles)
    ]
    return clusters, points, len(order), silhouette(vectors, labels)
