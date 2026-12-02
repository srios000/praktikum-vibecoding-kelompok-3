"""Sentence splitter that knows Indonesian and English abbreviations and decimals."""

import re

ABBREVIATIONS = {
    "dr",
    "drs",
    "prof",
    "ir",
    "no",
    "rp",
    "mr",
    "mrs",
    "ms",
    "st",
    "jl",
    "vs",
    "hj",
    "kh",
}
BOUNDARY = re.compile(r"""([.!?]["')\]]*)\s+(?=["'(\[]?[A-Z0-9])""")
DOTTED = re.compile(r"(?:[a-z]\.)+")


def is_abbreviation(token: str) -> bool:
    word = token.lower().strip("\"'([")
    return word.rstrip(".") in ABBREVIATIONS or bool(DOTTED.fullmatch(word))


def split_sentences(text: str) -> list[str]:
    sentences: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        start = 0
        for match in BOUNDARY.finditer(line):
            end = match.end(1)
            token = line[start:end].split()[-1]
            if match.group(1).startswith(".") and is_abbreviation(token):
                continue
            sentences.append(line[start:end].strip())
            start = match.end()
        if line[start:].strip():
            sentences.append(line[start:].strip())
    return sentences
