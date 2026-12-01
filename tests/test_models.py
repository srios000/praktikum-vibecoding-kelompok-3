"""Checks core/models.py against SPEC.md section 5.1 (Prompt log No 8)."""

import dataclasses
import typing
from pathlib import Path

import pytest

SPEC_FIELDS = {
    "Article": ["id", "title", "text", "url", "source", "published_at", "lang"],
    "Failure": ["input_ref", "reason"],
    "Summary": ["article_id", "sentences", "method", "fell_back"],
    "Cluster": ["id", "label", "keywords", "article_ids"],
    "Point": ["article_id", "x", "y", "cluster_id"],
    "RunResult": [
        "articles",
        "summaries",
        "clusters",
        "points",
        "failures",
        "k",
        "silhouette",
        "seconds",
    ],
}


@pytest.fixture
def models():
    return pytest.importorskip("core.models")


@pytest.mark.parametrize("name", list(SPEC_FIELDS))
def test_class_has_exactly_the_spec_fields_in_order(models, name):
    cls = getattr(models, name)
    assert dataclasses.is_dataclass(cls)
    assert [f.name for f in dataclasses.fields(cls)] == SPEC_FIELDS[name]


def test_no_defaults(models):
    for name in SPEC_FIELDS:
        for f in dataclasses.fields(getattr(models, name)):
            assert f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING, (
                name,
                f.name,
            )


def test_literal_values(models):
    lang = typing.get_type_hints(models.Article)["lang"]
    method = typing.get_type_hints(models.Summary)["method"]
    assert set(typing.get_args(lang)) == {"id", "en", "other"}
    assert set(typing.get_args(method)) == {"extractive", "llm"}


def test_does_not_import_fastapi_or_pydantic(models):
    src = Path(models.__file__).read_text(encoding="utf-8")
    assert "fastapi" not in src and "pydantic" not in src


def test_can_build_article_the_way_the_acceptance_tests_do(models):
    a = models.Article(
        id="a1", title="t", text="x", url=None, source=None, published_at=None, lang="id"
    )
    assert a.id == "a1" and a.url is None
