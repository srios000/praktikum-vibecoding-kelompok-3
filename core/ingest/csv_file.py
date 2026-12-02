"""CSV input (SPEC.md 5.3). Rows are numbered from the first data row as row 1."""

import csv
import io

from core.ingest.lang import detect_lang
from core.ingest.text import MIN_WORDS
from core.models import Article, Failure


def parse_csv(data: bytes) -> tuple[list[Article], list[Failure]]:
    content = data.decode("utf-8-sig", errors="replace")
    if not content.strip():
        return [], [Failure("CSV file", "The file is empty")]

    reader = csv.DictReader(io.StringIO(content))
    columns = reader.fieldnames or []
    articles: list[Article] = []
    failures: list[Failure] = []
    for number, row in enumerate(reader, start=1):
        ref = f"CSV row {number}"
        title = (row.get("title") or "").strip()
        text = (row.get("text") or "").strip()
        if "title" not in columns or not title:
            failures.append(Failure(ref, "Missing title"))
        elif "text" not in columns or not text:
            failures.append(Failure(ref, "Missing text"))
        elif len(text.split()) < MIN_WORDS:
            failures.append(Failure(ref, "Text too short to summarize"))
        else:
            articles.append(
                Article(
                    id=f"a{len(articles) + 1}",
                    title=title,
                    text=text,
                    url=(row.get("url") or "").strip() or None,
                    source=(row.get("source") or "").strip() or "csv",
                    published_at=(row.get("published_at") or "").strip() or None,
                    lang=detect_lang(text),
                )
            )
    return articles, failures
