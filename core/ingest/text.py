"""Pasted text input. Articles are separated by a line that contains only ---."""

import re

from core.ingest.lang import detect_lang
from core.models import Article, Failure

MIN_WORDS = 40


def parse_texts(raw: str) -> tuple[list[Article], list[Failure]]:
    articles: list[Article] = []
    failures: list[Failure] = []
    chunks = [c.strip() for c in re.split(r"^\s*---\s*$", raw, flags=re.MULTILINE)]
    for number, chunk in enumerate([c for c in chunks if c], start=1):
        title, _, body = chunk.partition("\n")
        body = body.strip()
        if len(body.split()) < MIN_WORDS:
            failures.append(Failure(f"Pasted article {number}", "Text too short to summarize"))
            continue
        articles.append(
            Article(
                id=f"a{len(articles) + 1}",
                title=title.strip(),
                text=body,
                url=None,
                source="pasted",
                published_at=None,
                lang=detect_lang(body),
            )
        )
    return articles, failures
