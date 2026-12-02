"""Measure LLM summaries and cluster names against SPEC F2 and F4 on the synthetic set.

Run from the repo root, in the same Python environment as the app:

    python3 scripts/measure_llm.py baseline    # the naive prompt in prompts/20_output.txt
    python3 scripts/measure_llm.py improved    # core/llm.py with the prompts in core/prompts/

It needs a running Ollama server with the model qwen3.5:4b.
The output is verbose on purpose: one block per call, then a summary table.
"""

import csv
import importlib.util
import os
import re
import socket
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    from core.ingest.lang import detect_lang
    from core.summarize import split_sentences
except ImportError as error:
    sys.exit(f"Cannot import the repo modules ({error}). Run: pip install -r requirements.txt")

CSV_PATH = ROOT / "data" / "synthetic" / "news_synthetic_45.csv"
TIMEOUT_SECONDS = 180
THINKING = re.compile(r"<think|thinking process|\bthinking\b:", re.IGNORECASE)
MARKDOWN = re.compile(r"\*\*|^#|^\s*[-*] ", re.MULTILINE)


def load_baseline():
    path = ROOT / "prompts" / "20_output.txt"
    loader = importlib.machinery.SourceFileLoader("baseline_llm", str(path))
    spec = importlib.util.spec_from_loader("baseline_llm", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module.summarize, module.name_cluster


def load_improved():
    """The app's own functions, wrapped to the same call shape as the baseline."""
    os.environ.setdefault("LLM_BASE_URL", "http://localhost:11434/v1")
    os.environ.setdefault("LLM_MODEL", "qwen3.5:4b")
    from core.cluster.keywords import top_keywords
    from core.llm import llm_cluster_name, llm_summary
    from core.models import Article

    def summarize(row):
        article = Article("a1", row["title"], row["text"], None, "csv", None, row["lang"])
        result = llm_summary(article, 3)
        return " ".join(result.sentences) if result else ""

    def name_cluster(group):
        articles = [
            Article(f"a{i}", r["title"], r["text"], None, "csv", None, r["lang"])
            for i, r in enumerate(group)
        ]
        keywords = top_keywords(articles, [list(range(len(articles)))])[0]
        return llm_cluster_name(keywords, [a.title for a in articles], group[0]["lang"]) or ""

    return summarize, name_cluster


def pick_samples(rows):
    """One Indonesian and one English article from each of the first four topics."""
    topics = list(dict.fromkeys(r["topic"] for r in rows))
    chosen = []
    for topic in topics[:4]:
        for lang in ("id", "en"):
            chosen.append(next(r for r in rows if r["topic"] == topic and r["lang"] == lang))
    return chosen


def pick_clusters(rows):
    """Three articles per topic, for the cluster name prompt."""
    topics = list(dict.fromkeys(r["topic"] for r in rows))
    return {t: [r for r in rows if r["topic"] == t][:3] for t in topics}


def shorten(text, limit=170):
    return text.replace("\n", "\\n")[:limit]


def call(function, argument):
    start = time.perf_counter()
    try:
        return function(argument), time.perf_counter() - start, None
    except Exception as error:
        return "", time.perf_counter() - start, f"{type(error).__name__}: {error}"[:120]


def check_summary(row, summary):
    flags = []
    total = len(row["text"].split())
    sentences = split_sentences(summary)
    used = sum(len(s.split()) for s in sentences)
    if not summary.strip():
        return ["kosong atau ditolak aturan"], total, 0, 0
    if THINKING.search(summary):
        flags.append("bocoran berpikir")
    if MARKDOWN.search(summary):
        flags.append("markdown")
    if not 1 <= len(sentences) <= 3:
        flags.append("jumlah kalimat")
    if used > 0.25 * total and len(sentences) != 1:
        flags.append("batas 25%")
    detected = detect_lang(summary)  # "other" on short text: not counted as a mismatch
    if detected in ("id", "en") and detected != row["lang"]:
        flags.append("bahasa")
    return flags, total, used, len(sentences)


def check_name(name):
    flags = []
    if not name.strip():
        return ["kosong atau ditolak aturan"]
    if THINKING.search(name):
        flags.append("bocoran berpikir")
    if MARKDOWN.search(name) or "\n" in name.strip():
        flags.append("format")
    if not 2 <= len(name.split()) <= 4:
        flags.append("2 sampai 4 kata")
    return flags


def verdict(error, flags):
    return error or ", ".join(flags) or "sesuai aturan"


def report(title, results):
    count = len(results)
    errors = sum(1 for r in results if r["error"])
    bad = sum(1 for r in results if r["flags"])
    seconds = sum(r["seconds"] for r in results) / max(count, 1)
    tally = {}
    for r in results:
        for flag in r["flags"]:
            tally[flag] = tally.get(flag, 0) + 1
    print(f"\n{title}: {count} panggilan, error {errors}, ada pelanggaran {bad} dari {count}")
    detail = tally or "tidak ada pelanggaran"
    print(f"  rata-rata {seconds:.1f} detik per panggilan, rincian: {detail}")


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("baseline", "improved"):
        sys.exit("Usage: python3 scripts/measure_llm.py baseline|improved")
    improved = sys.argv[1] == "improved"
    socket.setdefaulttimeout(TIMEOUT_SECONDS)
    summarize, name_cluster = load_improved() if improved else load_baseline()
    rows = list(csv.DictReader(CSV_PATH.open(encoding="utf-8")))

    print("=== RINGKASAN (8 artikel: 1 ID dan 1 EN dari 4 topik) ===")
    summaries = []
    for index, row in enumerate(pick_samples(rows), start=1):
        text, seconds, error = call(summarize, row if improved else row["text"])
        flags, total, used, count = check_summary(row, text) if not error else ([], 0, 0, 0)
        summaries.append({"flags": flags, "seconds": seconds, "error": error})
        print(
            f"[S{index:02d}] {row['topic']}/{row['lang']} | {seconds:.1f} s | "
            f"artikel {total} kata, "
            f"ringkasan {used} kata {count} kalimat | {verdict(error, flags)}"
        )
        print(f"      {shorten(text)}")

    print("\n=== NAMA KLASTER (5 topik, 3 artikel per topik) ===")
    names = []
    for index, (topic, group) in enumerate(pick_clusters(rows).items(), start=1):
        text, seconds, error = call(name_cluster, group if improved else [r["text"] for r in group])
        flags = check_name(text) if not error else []
        names.append({"flags": flags, "seconds": seconds, "error": error})
        print(f"[N{index:02d}] topik {topic} | {seconds:.1f} s | {verdict(error, flags)}")
        print(f"      {shorten(text)}")

    report("RINGKASAN", summaries)
    report("NAMA KLASTER", names)


if __name__ == "__main__":
    main()
