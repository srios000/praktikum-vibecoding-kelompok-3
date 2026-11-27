# Contributing

## Workflow

1. Pick an issue from the project board. Assign yourself and move it to **In Progress**.
2. Branch from `main`: `<type>/<issue-number>-<short-slug>`
   - e.g. `feat/7-url-ingest`, `fix/18-csv-encoding`, `docs/2-spec`
3. Commit with [Conventional Commits](https://www.conventionalcommits.org/): `feat: extract article body from url`
4. Open a PR into `main`. Put `Closes #<issue>` in the description.
5. At least **1 approval** from someone other than the author. The reviewer runs the app on the PR branch, not just reads the diff.
6. Merge with **Create a merge commit**, then delete the branch. Don't squash: each commit has to stay in history so it lines up with `PROMPT_LOG.md`.

Everything must be on `main` by **2 Dec 2026, 23:59 WIB**. Commits after that are not graded.

## Vibe coding rules

These come from the assignment and are graded.

- **Spec first.** `SPEC.md` (goal, features, user flow, data structures) is merged before any feature code. Paste the relevant part of it into your prompts as context.
- **One prompt, one feature or module.** Never ask the LLM for the whole app at once.
- **Run it before you commit it.** LLM output is run and read before it is committed. If you can't explain a line, don't commit it: anyone can be asked about any line at the presentation.
- **Log important prompts as you go**, failed ones included, in the same PR as the code they produced. A log rebuilt at the end, or one that doesn't match the commit history, caps the prompt engineering score at 50.
- **On an error, diagnose first.** Write down what you think caused it before asking the LLM to fix it, and put that analysis in the log entry.
- **Say when you edited LLM output by hand.** Add a commit body line like `Manual: replaced X with Y because Z`. The presentation has a section on manual changes and their reasons.
- No copying whole projects from the internet or from other groups.

### Prompt log

`PROMPT_LOG.md` is owned by the prompt engineer (**Taufiq**), who keeps its format and numbering consistent and checks it in every PR. Anyone who used a prompt for code in a PR adds the row in that PR.

The table has exactly these columns:

| No | Tanggal | Anggota | Alat LLM | Tujuan Prompt | Prompt | Ringkasan Respons | Hasil | Tindak Lanjut |
|---|---|---|---|---|---|---|---|---|

- **Hasil** is one of `berhasil`, `berhasil sebagian`, `gagal`.
- **Prompt** holds the full prompt text. Use `<br>` for line breaks. If it is longer than about 15 lines, put it in `prompts/<No>.md` and link it from the cell.
- End **Tujuan Prompt** with the techniques used in brackets, e.g. `(role prompting, constraint prompting)`. We need at least 4 different techniques, each with a before/after comparison for the report.
- Prompts that live inside the app (summarization, cluster naming, synthetic data generation) are logged too, every revision.
- Append new rows at the bottom. On a merge conflict, keep both rows and renumber.

## Rules

- **Never commit secrets.** Use `.env` (git-ignored). Add new keys to `.env.example` with an empty value. A key found in the repo costs 10 points.
- **The app runs without the LLM.** If `LLM_BASE_URL` is empty or the server is down, summaries fall back to extractive and cluster labels to keywords, and the UI shows a notice. The demo never depends on the LLM being up.
- **Python 3.12.** Every Python dependency goes in `requirements.txt`, pinned with `==`, in the same commit that first imports it. Dev tools go in `requirements-dev.txt`.
- **Indonesian and English.** Every text step handles both: stopwords for both languages, multilingual embedding models only, and test data in both.
- **Datasets are public or made by us**, each listed in `data/README.md` with its kind, source and license. Order of work: synthetic data first, then articles scraped from news outlets, then social media (Reddit, Twitter) later. Keep a backup CSV of at least 30 articles in `data/` for the demo.
- **Summaries are at most 3 sentences or 25% of the article**, whichever is shorter. Enforce it in code, not only in the prompt.
- **One bad article never stops the batch.** A failed URL or broken CSV row becomes a failure record with a readable message, shown in the UI, and the rest keep processing.
- **Results are reproducible.** Set seeds / `random_state` for anything random, so the demo shows the same clusters every run.

## Project layout

```
api/                  FastAPI: routes and request/response schemas only
  main.py             app, /api routes, serves web/dist
core/                 pure Python, no FastAPI imports
  config.py           env vars
  models.py           domain dataclasses
  ingest/             url, text, csv -> Article
  summarize/
  cluster/            vectorize, cluster, label, reduce to 2D
  llm.py              the only module that talks to the LLM server
  pipeline.py         runs the steps in order
web/                  Astro + React islands + Tailwind
  src/components/     atoms/ molecules/ organisms/ templates/
  src/pages/
  src/lib/            api.ts, api-types.ts, stores.ts
  src/styles/         global.css (theme tokens)
tests/
data/
```

## Running locally

```
pip install -r requirements-dev.txt
uvicorn api.main:app --reload          # http://127.0.0.1:8000, API docs at /docs
cd web && npm install && npm run dev   # http://localhost:4321, /api is proxied to :8000
```

For graders, the README only needs `pip install -r requirements.txt` and `uvicorn api.main:app`: FastAPI serves the built site from `web/dist`. `web/dist` is git-ignored during development. Before the deadline the integrator runs `npm --prefix web run build` and commits it with `git add -f web/dist`. Nobody else commits `web/dist`.

## Frontend

### Atomic Design

| Level | Folder | Contains |
|---|---|---|
| Atoms | `web/src/components/atoms/` | Smallest pieces: Button, Badge, Input, Card. No business logic, no API calls. |
| Molecules | `web/src/components/molecules/` | A few atoms with one job: summary length slider, keyword chips, failed URL row. Plain props only. |
| Organisms | `web/src/components/organisms/` | Sections that know domain types: article input panel (URL / text / CSV tabs), cluster card, article list, cluster scatter plot. |
| Templates | `web/src/components/templates/` | Page layouts with slots (`<slot />`, named slots). No data. |
| Pages | `web/src/pages/` | Pick a template, place organisms, set hydration. |

- Import only from lower levels. Never upward, never across the same level.
- One component per file, file and component named in PascalCase (`ClusterCard.astro`, `SummaryLengthSlider.tsx`).
- `.astro` for anything static, `.tsx` (React) only when it needs state or events. React components can only import React components, so an interactive organism uses `.tsx` atoms.
- Hydration directives (`client:load`, `client:visible`) are set only in pages, so it's easy to see what ships JavaScript.
- State shared between islands lives in nanostores in `web/src/lib/stores.ts`, not in props threaded through Astro.

### Variants

- A visual difference of the same component is a `variant` prop, not a new component. Build class lists with `cva` and always set `defaultVariants`.
- Name variant props consistently: `variant`, `size`, and domain ones like `status` (`"ok" | "failed"`).
- No boolean style props (`isPrimary`, `large`). Use a variant.
- `class` / `className` passed in from outside is for layout only (spacing, width, placement), not for restyling.
- Colors come from theme tokens in `src/styles/global.css` (`@theme`), never hard-coded hex. That includes the cluster palette for the plot.

### Talking to the API

- Only `web/src/lib/api.ts` calls the backend. Components never call `fetch` directly.
- Response and request types in `web/src/lib/api-types.ts` are generated from FastAPI's OpenAPI schema with `openapi-typescript`. Don't edit that file by hand: regenerate it whenever `api/schemas.py` changes, and commit both in the same PR.
- Show loading and failure states for every call. Per-article failures come back in the response body and are shown next to the article.

## Backend

### API (`api/`)

- Routes are thin: validate with Pydantic, call `core/`, return. No scraping, ML or LLM code in route functions.
- Request and response models live in `api/schemas.py`. Changing them changes the frontend contract: label the PR `contract`.
- HTTP errors (4xx) are only for invalid requests. Expected per-article failures are values in a successful response.
- All routes are under `/api` so they never collide with the static site.

### Core (`core/`)

- Domain types are dataclasses in `core/models.py` (`Article`, `Summary`, `Cluster`, `ClusterResult`, ...). Modules pass these, not loose dicts. DataFrames are fine inside a module, not between modules.
- Every input path (URL, pasted text, CSV) returns the same `Article` type. Code after ingest doesn't know where an article came from.
- Expected failures (bad URL, paywall, empty text, missing CSV column) are returned as values with a message. Raise only on bugs.
- Every network call has a timeout.
- App code reads env vars only through `core/config.py`, never `os.environ` directly.
- Only `core/llm.py` talks to the LLM server (OpenAI-compatible API, a ~4B open model such as Gemma 4 or Qwen 3.5). Its prompts live in `core/prompts/`, not inline, so revisions are easy to diff and log.

## Tests

- pytest in `tests/`, mirroring `core/` (`core/cluster/label.py` → `tests/cluster/test_label.py`). API routes are tested with FastAPI's `TestClient`.
- Tests never hit the network or an LLM. Mock fetches and use saved HTML/text in `tests/fixtures/`.
- Run `pytest` and `ruff check` before opening a PR, plus `npm --prefix web run build` if you touched `web/`.
- Bugs found while testing become issues labelled `bug`, with steps to reproduce and the input that caused it.

## Labels

| Label | Meaning |
|---|---|
| `role: product-owner` · `role: prompt-engineer` · `role: reviewer-tester` · `role: integrator` | Owning role |
| `area: web` · `area: api` · `area: core` · `area: data` | Part of the codebase |
| `P0` · `P1` · `P2` | Required feature or acceptance criterion · should ship · optional |
| `bug` | Found in testing. Include steps to reproduce |
| `contract` | Touches `api/schemas.py` or `core/models.py` |
| `blocked` | Waiting on something. Say what in a comment |

## Project board

Columns: `Todo` → `In Progress` → `In Review` → `Done`.

- Open a PR as soon as there is something to look at, and move the issue to **In Review**.
- Merging the PR with `Closes #N` closes the issue and moves it to **Done**.
