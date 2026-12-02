"""Tiny language detector: counts Indonesian and English stop words."""

import re
from typing import Literal

ID_WORDS = {
    "yang",
    "dan",
    "di",
    "untuk",
    "dengan",
    "dalam",
    "pada",
    "itu",
    "ini",
    "akan",
    "dari",
    "oleh",
    "serta",
    "juga",
    "telah",
    "sebuah",
    "menurut",
    "tersebut",
    "kepada",
    "sebagai",
    "karena",
    "tidak",
    "atau",
    "para",
    "hingga",
    "setelah",
    "sudah",
    "masih",
    "bagi",
    "agar",
}
EN_WORDS = {
    "the",
    "and",
    "of",
    "to",
    "in",
    "for",
    "with",
    "that",
    "is",
    "was",
    "on",
    "by",
    "as",
    "at",
    "from",
    "has",
    "have",
    "said",
    "will",
    "are",
    "be",
    "an",
    "its",
    "this",
    "it",
    "which",
    "after",
    "their",
}


def detect_lang(text: str) -> Literal["id", "en", "other"]:
    words = re.findall(r"[a-zA-Z']+", text.lower())
    id_hits = sum(w in ID_WORDS for w in words)
    en_hits = sum(w in EN_WORDS for w in words)
    if id_hits == en_hits:
        return "other"
    return "id" if id_hits > en_hits else "en"
