"""Clustering, labels and 2D map, SPEC.md F3, F4, F6 and section 8, on the 45 synthetic articles.

The synthetic CSV records each article's intended topic and its Indonesian/English pair,
so cluster quality is checked automatically.
"""

import math
from collections import Counter

import pytest

pytestmark = pytest.mark.slow

STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "ini", "itu", "dengan", "untuk", "pada", "dalam",
    "akan", "juga", "tidak", "atau", "adalah", "the", "and", "of", "to", "in", "a", "an",
    "is", "for", "on", "with", "that", "this", "was", "were", "by", "at",
}


@pytest.fixture
def result(cluster_articles, synthetic_articles):
    return cluster_articles(synthetic_articles, k=None)


def assignment(clusters):
    return {aid: c.id for c in clusters for aid in c.article_ids}


def test_auto_k_is_between_3_and_8(result):
    clusters, _, k, silhouette = result
    assert 3 <= k <= 8
    assert len(clusters) == k
    assert silhouette is None or -1 <= silhouette <= 1


def test_every_article_is_in_exactly_one_cluster(result, synthetic_articles):
    clusters, _, _, _ = result
    ids = [aid for c in clusters for aid in c.article_ids]
    assert sorted(ids) == sorted(a.id for a in synthetic_articles)


def test_each_cluster_is_dominated_by_one_topic(result, synthetic_topics):
    clusters, _, _, _ = result
    report = []
    for c in clusters:
        topics = Counter(synthetic_topics[aid] for aid in c.article_ids)
        top, count = topics.most_common(1)[0]
        report.append(f"cluster {c.id} ({c.label}): {dict(topics)}")
        assert count / len(c.article_ids) > 0.5, "\n".join(report)


def test_overall_purity_is_at_least_80_percent(result, synthetic_topics):
    clusters, _, _, _ = result
    majority = sum(
        Counter(synthetic_topics[aid] for aid in c.article_ids).most_common(1)[0][1]
        for c in clusters
    )
    purity = majority / len(synthetic_topics)
    assert purity >= 0.8, f"purity {purity:.2f}"


def test_indonesian_and_english_pairs_land_together(result, synthetic_pairs):
    clusters, _, _, _ = result
    where = assignment(clusters)
    together = [p for p in synthetic_pairs if where[p[0]] == where[p[1]]]
    share = len(together) / len(synthetic_pairs)
    assert share >= 0.8, f"only {len(together)} of {len(synthetic_pairs)} ID/EN pairs together"


def test_manual_k_is_respected(cluster_articles, synthetic_articles):
    for k in (3, 5, 8):
        clusters, _, got_k, _ = cluster_articles(synthetic_articles, k=k)
        assert got_k == k and len(clusters) == k


def test_labels_are_three_real_keywords(result):
    clusters, _, _, _ = result
    for c in clusters:
        assert len(c.keywords) == 3, c
        assert c.label.strip(), c
        assert not [w for w in c.keywords if w.lower() in STOPWORDS], c.keywords


def test_labels_differ_between_clusters(result):
    clusters, _, _, _ = result
    labels = [c.label for c in clusters]
    assert len(set(labels)) == len(labels), labels


def test_one_point_per_article_matching_its_cluster(result, synthetic_articles):
    clusters, points, _, _ = result
    where = assignment(clusters)
    assert sorted(p.article_id for p in points) == sorted(a.id for a in synthetic_articles)
    for p in points:
        assert p.cluster_id == where[p.article_id]
        assert math.isfinite(p.x) and math.isfinite(p.y)


def test_same_input_gives_the_same_clusters(cluster_articles, synthetic_articles):
    first = cluster_articles(synthetic_articles, k=None)
    second = cluster_articles(synthetic_articles, k=None)
    assert assignment(first[0]) == assignment(second[0])
    assert [(p.x, p.y) for p in first[1]] == [(p.x, p.y) for p in second[1]]
