"""Input paths. Every path returns (articles, failures) of the same Article type."""

from core.ingest.csv_file import parse_csv
from core.ingest.text import parse_texts
from core.ingest.url import fetch_urls

__all__ = ["fetch_urls", "parse_csv", "parse_texts"]
