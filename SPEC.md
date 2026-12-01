# SPEC: News Summarizer and Clusterer

Kelompok 3 · Topik 4, Peringkas dan Pengelompok Berita · Draft, 27 Nov 2026

This spec is the starting context for every prompt. Paste the relevant section into the prompt instead of describing the feature again.

## 1. Goal

Readers can't keep up with the volume of daily news. The app takes a batch of news articles, summarizes each one, and groups them by topic, so a reader can see the main issues of the day at a glance.

Articles can be in Indonesian or English, and one batch can mix both. Articles on the same topic should land in the same cluster whatever their language.

### Scope

In scope: one batch at a time, up to 100 articles, input by URL, pasted text, or CSV; per-article summaries; topic clusters with automatic labels; a 2D map of the articles.

Out of scope: user accounts, saving results between visits, scheduled or live news feeds, sites that need JavaScript to render, getting around paywalls or blocks, and social media input (planned for later, see section 7).

## 2. Features

Priority: **P0** is a required feature from the assignment, **P1** should ship, **P2** is optional.

| ID | Feature | Priority |
|---|---|---|
| F1 | Three input methods: URLs, pasted text, CSV | P0 |
| F2 | Summary per article, adjustable length | P0 |
| F3 | Text representation and clustering | P0 |
| F4 | Automatic label per cluster | P0 |
| F5 | Results view per cluster | P0 |
| F6 | 2D scatter plot colored by cluster | P0 |
| F7 | Failure list for inputs that couldn't be processed | P0 |
| F8 | LLM summaries and cluster names, with fallback | P1 |
| F9 | Export results to CSV | P2 |
| F10 | Combined summary per cluster | P2 |
| F11 | ROUGE evaluation against IndoSum reference summaries | P2 |

### F1. Input

The user can combine all three methods in one batch.

- **URLs:** a text area, one URL per line. Each URL is downloaded with a 10 second timeout and its article body is extracted (trafilatura). Duplicate URLs are processed once.
- **Pasted text:** a text area for one or more articles. Articles are separated by a line containing only `---`. The first line of each article is its title.
- **CSV:** an uploaded file with the columns in section 5.3. UTF-8, comma-separated. Rows missing `title` or `text` become failures. Rows are numbered from the first data row as row 1; the header row is not counted.

Text shorter than 40 words after extraction is a failure ("Text too short to summarize"). The batch limit is 100 articles; anything above is rejected before processing with a clear message.

### F2. Summary

- **Length:** a slider from 1 to 3 sentences, default 3. The summary is also at most 25% of the article's word count: if it is longer, the lowest-ranked sentences are dropped until it fits, keeping at least one sentence.
- **Extractive (default and fallback):** TextRank written by us. Split the article into sentences, build a sentence similarity graph (TF-IDF cosine), rank with PageRank (networkx), and output the top sentences in their original order.
- **Abstractive (F8):** when the LLM is configured and reachable, the user can choose it. Its output goes through the same length check. If the LLM fails, times out, or breaks the length rule, that article falls back to extractive and is marked as such.
- **Sentence splitting:** a regex splitter that handles both languages, including abbreviations (`dr.`, `No.`, `Rp.`, `Mr.`, `U.S.`) and decimal numbers (`2,5`, `3.14`).

### F3. Representation and clustering

- **Representation:** multilingual sentence embeddings of `title + text` (first 512 tokens), using `paraphrase-multilingual-MiniLM-L12-v2`. *Proposed, see section 9.*
- **Clustering:** agglomerative clustering (cosine distance, average linkage) first. K-Means and HDBSCAN are compared later on the same test sets.
- **Number of clusters:** "Auto" picks k from 3 to min(8, n − 1) by the highest silhouette score. The user can also set k by hand.
- **Minimum input:** clustering needs at least 3 successful articles. With fewer, the app shows summaries only and says why.

### F4. Cluster labels

- The top 3 keywords per cluster by c-TF-IDF (each cluster's articles joined into one document, compared against the other clusters), with Indonesian and English stopwords removed.
- With the LLM (F8), a short 2 to 4 word name is generated from the keywords and titles. The keywords stay visible under the name. Without the LLM, the keywords are the label.

### F5. Results view

For each cluster, sorted by article count (largest first): label, article count, then each article's title, source, language, and summary. Each article links to its URL when it has one. A summary that fell back from LLM to extractive shows a small note.

### F6. 2D map

All successful articles projected to 2D with PCA, one point each, colored by cluster with the same colors as the results view. Hovering shows the title and cluster label. Clicking a point scrolls to that article in the results view.

### F7. Failures

A separate section lists every input that failed, with the URL, CSV row number, or pasted-article number and a readable reason: "Request timed out", "Page returned 403 (site blocks scraping)", "Page returned 404", "No article text found", "Text too short to summarize", "Missing title", "Missing text". A failure never stops the rest of the batch.

## 3. User flow

The app is a single page with two parts.

1. **Input.** The user adds articles through any of the three tabs (URLs, Text, CSV). Below the tabs: summary length (1 to 3), summary method (Extractive / LLM; LLM is disabled with a note when the server isn't available), and number of clusters (Auto / 3 to 8).
2. **Process.** The user clicks *Summarize and cluster*. The button is disabled and a progress message is shown while the request runs.
3. **Results.** The page shows, in order: a short run summary (articles processed, failed, clusters found, time taken), the 2D map, the cluster list, and the failure list.
4. **Adjust.** The user can change the settings and run again on the same input without re-entering it.

## 4. Architecture

```
Browser (Astro page + React islands)
   │  POST /api/process  (JSON, or multipart when a CSV is attached)
   ▼
FastAPI  api/  ── validates, calls core.pipeline.run()
   ▼
core/pipeline:  ingest → summarize → embed → cluster → label → project 2D
   │                          │
   │                          └─ core/llm.py ──► local LLM server (optional)
   ▼
JSON response (section 5.4)
```

Everything runs in one request. If 30 articles with the LLM take too long for one request, we switch to a job id plus a polling endpoint (section 9).

## 5. Data structures

### 5.1 Domain types (`core/models.py`)

```python
@dataclass
class Article:
    id: str                 # stable within a run, e.g. "a7"
    title: str
    text: str
    url: str | None
    source: str | None      # site name or "pasted" / "csv"
    published_at: str | None  # ISO 8601 date if known
    lang: Literal["id", "en", "other"]

@dataclass
class Failure:
    input_ref: str          # the URL, "CSV row 12", or "Pasted article 3"
    reason: str             # readable message shown to the user

@dataclass
class Summary:
    article_id: str
    sentences: list[str]
    method: Literal["extractive", "llm"]
    fell_back: bool         # True if LLM was requested but extractive was used

@dataclass
class Cluster:
    id: int
    label: str              # LLM name, or keywords joined with ", "
    keywords: list[str]     # top 3 c-TF-IDF terms
    article_ids: list[str]

@dataclass
class Point:
    article_id: str
    x: float
    y: float
    cluster_id: int

@dataclass
class RunResult:
    articles: list[Article]
    summaries: list[Summary]
    clusters: list[Cluster]
    points: list[Point]
    failures: list[Failure]
    k: int
    silhouette: float | None
    seconds: float
```

### 5.2 Run settings (request, `api/schemas.py`)

```python
class RunSettings(BaseModel):
    summary_sentences: int      # 1–3, default 3
    summary_method: Literal["extractive", "llm"]  # default "extractive"
    k: int | None               # None = auto, otherwise 3–8
```

### 5.3 CSV input

| Column | Required | Notes |
|---|---|---|
| `title` | yes | |
| `text` | yes | full article text |
| `url` | no | |
| `source` | no | e.g. "Kompas", "BBC" |
| `published_at` | no | ISO 8601 date |

Extra columns are ignored. The same columns are used for every dataset in `data/`.

### 5.4 API

`POST /api/process`

Request:

```json
{
  "urls": ["https://example.com/news/1"],
  "texts": ["Judul artikel\nIsi artikel..."],
  "settings": {"summary_sentences": 3, "summary_method": "extractive", "k": null}
}
```

A CSV is sent as `multipart/form-data` with the JSON above in a `payload` field and the file in `csv`.

Response: `RunResult` from section 5.1 as JSON. `GET /api/health` returns `{"status": "ok", "llm": true|false}` so the UI knows whether to enable the LLM option.

## 6. LLM

A local open model of about 4B parameters (Gemma 4 or Qwen 3.5) served through an OpenAI-compatible API, configured with `LLM_BASE_URL` and `LLM_MODEL`. It is used for abstractive summaries (F2) and cluster names (F4), with a 60 second timeout per call. The app works fully without it. The prompts live in `core/prompts/`, and every revision is logged in `PROMPT_LOG.md`.

## 7. Data

Work in this order:

1. **Synthetic:** about 45 articles generated by us with an LLM, in Indonesian and English, across at least 3 clearly different topics (e.g. sports, economy, technology), with the intended topic recorded for checking clusters. The generating prompt is logged.
2. **Scraped news:** articles from news outlets (e.g. Detik, Kompas, CNN Indonesia, Antara, BBC), checked by hand and saved as CSV. This is the backup set for the demo.
3. **Social media (later):** Reddit and Twitter posts. Out of scope for the deadline unless time allows.

Baselines: IndoSum (Indonesian, with categories and reference summaries) and BBC News (English, 5 categories). Every file is listed in `data/README.md` with its source and license.

## 8. Acceptance criteria

From the assignment, checked before the demo:

- A batch of at least 30 articles is processed in one run.
- Every summary is at most 3 sentences and at most 25% of the article.
- A batch with articles from different topics gives at least 3 sensible clusters: on the synthetic set, each cluster is dominated by one intended topic.
- A failed URL shows a clear error and the other articles still finish.

Our own additions:

- An Indonesian article and an English article on the same topic land in the same cluster on the synthetic set.
- Results are the same on every run with the same input and settings.
- With `LLM_BASE_URL` empty, every feature except F8 works.

Test inputs to keep in `tests/fixtures/`: the synthetic set, a mixed batch with one paywalled URL, one 404 URL and one non-article URL, a CSV with a missing column, and a CSV with an empty `text` row.

## 9. Open questions

The choices above for these items are proposals until confirmed.

1. **Text representation:** multilingual MiniLM (proposed) or multilingual-e5-small? Decide after comparing silhouette and cluster purity on the synthetic set.
2. **Clustering comparison:** which metrics go in the report when comparing agglomerative with K-Means and HDBSCAN (silhouette, purity against the synthetic topics)?
3. **LLM runtime:** which server (Ollama, LM Studio, llama.cpp) and which exact model tag. Does the demo laptop run it fast enough for 30 articles?
4. **Long requests:** keep one synchronous request, or add a job and polling endpoint if a 30-article LLM run takes over a minute?
5. **Optional features:** which of F9 to F11 to build.
6. **Chart library** for F6 in the frontend (Plotly, ECharts, or plain SVG).
