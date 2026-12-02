"""Per-article summaries."""

from core.summarize.extractive import summarize
from core.summarize.splitter import split_sentences

__all__ = ["split_sentences", "summarize"]
