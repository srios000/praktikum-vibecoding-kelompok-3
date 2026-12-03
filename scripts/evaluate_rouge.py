"""F11: ROUGE of our summaries against the IndoSum reference summaries.

Run from the repo root, in the same Python environment as the app:

    python scripts/evaluate_rouge.py PATH/TO/test.01.jsonl --limit 100 --sentences 3

The file is one IndoSum fold in JSON Lines. Two layouts are read: the flat one of the
Hugging Face mirror joshuasiagian/indosum ("paragraph" and "summary" strings) and the original
kata-ai/indosum one (tokenized "paragraphs" and "summary"). IndoSum is not stored in this repo.

Methods: "lead" (the first n sentences, the usual baseline), "extractive" (core/summarize),
and "llm" (core/llm.py, with the extractive fallback of F8; needs LLM_BASE_URL and LLM_MODEL).
The score is the F1 of ROUGE-1, ROUGE-2 and ROUGE-L on lowercased word tokens, without stemming
(there is no standard Indonesian stemmer in the original ROUGE script), averaged over articles.
"""

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.models import Article  # noqa: E402
from core.summarize import split_sentences, summarize  # noqa: E402

TOKEN = re.compile(r"\w+")


def tokens(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


def f1(overlap: int, candidate: int, reference: int) -> float:
    if overlap == 0:
        return 0.0
    precision, recall = overlap / candidate, overlap / reference
    return 2 * precision * recall / (precision + recall)


def rouge_n(candidate: list[str], reference: list[str], n: int) -> float:
    def grams(words: list[str]) -> Counter:
        return Counter(tuple(words[i : i + n]) for i in range(len(words) - n + 1))

    cand, ref = grams(candidate), grams(reference)
    return f1(sum((cand & ref).values()), sum(cand.values()), sum(ref.values()))


def lcs_length(a: list[str], b: list[str]) -> int:
    previous = [0] * (len(b) + 1)
    for x in a:
        current = [0]
        for j, y in enumerate(b, start=1):
            current.append(previous[j - 1] + 1 if x == y else max(previous[j], current[j - 1]))
        previous = current
    return previous[-1]


def rouge_l(candidate: list[str], reference: list[str]) -> float:
    return f1(lcs_length(candidate, reference), len(candidate), len(reference))


def scores(candidate: str, reference: str) -> dict[str, float]:
    cand, ref = tokens(candidate), tokens(reference)
    return {
        "rouge1": rouge_n(cand, ref, 1),
        "rouge2": rouge_n(cand, ref, 2),
        "rougeL": rouge_l(cand, ref),
    }


@dataclass
class Item:
    text: str
    reference: str


def join_tokens(nested) -> str:
    """Original IndoSum: paragraphs > sentences > tokens, or sentences > tokens."""
    if isinstance(nested, str):
        return nested
    return " ".join(join_tokens(part) for part in nested)


def load(path: Path, limit: int) -> list[Item]:
    items = []
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            if len(items) == limit:
                break
            row = json.loads(line)
            text = row.get("paragraph") or join_tokens(row.get("paragraphs", []))
            reference = join_tokens(row.get("summary", ""))
            if text.strip() and reference.strip():
                items.append(Item(text, reference))
    return items


def summarize_with(method: str, item: Item, index: int, n_sentences: int) -> tuple[str, bool]:
    """The summary text, and whether the LLM method fell back to extractive."""
    article = Article(f"a{index}", "", item.text, None, "indosum", None, "id")
    if method == "lead":
        return " ".join(split_sentences(item.text)[:n_sentences]), False
    if method == "llm":
        from core.llm import LLMError, llm_summary

        try:
            summary = llm_summary(article, n_sentences)
        except LLMError:
            summary = None
        if summary is not None:
            return " ".join(summary.sentences), False
        return " ".join(summarize(article, n_sentences).sentences), True
    return " ".join(summarize(article, n_sentences).sentences), False


def evaluate(items: list[Item], method: str, n_sentences: int) -> dict[str, float]:
    totals = Counter()
    fell_back = 0
    for index, item in enumerate(items, start=1):
        candidate, fallback = summarize_with(method, item, index, n_sentences)
        fell_back += fallback
        totals.update(scores(candidate, item.reference))
        totals["words"] += len(candidate.split())
    count = len(items)
    result = {key: value / count for key, value in totals.items()}
    result["fell_back"] = fell_back
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("path", type=Path, help="an IndoSum fold in JSON Lines")
    parser.add_argument("--limit", type=int, default=100, help="articles, from the top of the file")
    parser.add_argument("--sentences", type=int, default=3, choices=(1, 2, 3))
    parser.add_argument(
        "--methods",
        nargs="+",
        default=["lead", "extractive"],
        choices=("lead", "extractive", "llm"),
    )
    args = parser.parse_args()

    items = load(args.path, args.limit)
    reference_words = sum(len(item.reference.split()) for item in items) / len(items)
    article_words = sum(len(item.text.split()) for item in items) / len(items)
    print(f"{len(items)} articles from {args.path.name}, n = {args.sentences} sentences")
    print(f"average words: article {article_words:.0f}, reference summary {reference_words:.0f}")
    print()
    header = ("method", "ROUGE-1", "ROUGE-2", "ROUGE-L", "words", "fallback")
    print("{:<11} {:>8} {:>8} {:>8} {:>6} {:>9}".format(*header))
    for method in args.methods:
        r = evaluate(items, method, args.sentences)
        print(
            f"{method:<11} {r['rouge1']:>8.3f} {r['rouge2']:>8.3f} {r['rougeL']:>8.3f}"
            f" {r['words']:>6.0f} {r['fell_back']:>9}"
        )


if __name__ == "__main__":
    main()
