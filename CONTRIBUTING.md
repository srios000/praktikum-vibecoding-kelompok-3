# Contributing

## Workflow

1. Pick an issue from the project board. Assign yourself and move it to **In Progress**.
2. Branch from `main`: `<type>/<issue-number>-<short-slug>`
   - e.g. `feat/7-url-ingest`, `fix/18-csv-encoding`, `docs/2-spec`
3. Commit with [Conventional Commits](https://www.conventionalcommits.org/): `feat: extract article body from url`
4. Open a PR into `main`. Put `Closes #<issue>` in the description.
5. At least **1 approval** is required, from the reviewer/tester whenever possible. The reviewer runs the app on the PR branch, not just reads the diff.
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

`PROMPT_LOG.md` is one table with exactly these columns:

| No | Tanggal | Anggota | Alat LLM | Tujuan Prompt | Prompt | Ringkasan Respons | Hasil | Tindak Lanjut |
|---|---|---|---|---|---|---|---|---|

- **Hasil** is one of `berhasil`, `berhasil sebagian`, `gagal`.
- **Prompt** holds the full prompt text. Use `<br>` for line breaks. If it is longer than about 15 lines, put it in `prompts/<No>.md` and link it from the cell.
- End **Tujuan Prompt** with the techniques used in brackets, e.g. `(role prompting, constraint prompting)`. We need at least 4 different techniques, each with a before/after comparison for the report.
- Prompts that live inside the app (e.g. the summarization prompt) are logged too, every revision.
- Append new rows at the bottom. On a merge conflict, keep both rows and renumber.

## Rules

- **Never commit secrets.** Use `.env` (git-ignored). Add new keys to `.env.example` with an empty value. A key found in the repo costs 10 points.
- **The app runs without an API key.** LLM features fall back to the offline path (e.g. extractive summary) and show a notice, so the demo never depends on a quota.
- **Every dependency goes in `requirements.txt`**, pinned with `==`, in the same commit that first imports it. Dev tools (pytest, ruff) go in `requirements-dev.txt`.
- **Setup stays two commands:** `pip install -r requirements.txt` and `streamlit run streamlit_app.py`. If you add a step, update the README in the same PR.
- **Datasets are public or made by us**, with the source written in `data/README.md`. Keep a backup CSV of at least 30 articles in `data/` for the demo, since news sites block scraping.
- **Summaries are at most 3 sentences or 25% of the article**, whichever is shorter. Enforce it in code, not only in the prompt.
- **One bad article never stops the batch.** A failed URL or broken CSV row becomes a failure record with a readable message, shown in the UI, and the rest keep processing.
- **Results are reproducible.** Set `random_state` / seeds for K-Means, UMAP, and anything else random, so the demo shows the same clusters every run.

## Project layout

```
streamlit_app.py        entry point: page config + st.navigation
core/                   pure Python, never imports streamlit
  config.py             env vars
  models.py             domain dataclasses
  ingest/               url, text, csv -> Article
  summarize/
  cluster/              vectorize, cluster, label, reduce to 2D
  pipeline.py           runs the steps in order
ui/
  atoms/  molecules/  organisms/  templates/  pages/
  state.py              session_state keys
  cached.py             st.cache_* wrappers around core
  tokens.py             colors for plots
tests/
data/
.streamlit/config.toml  theme
```

## Frontend

### Atomic Design

| Level | Folder | Contains |
|---|---|---|
| Atoms | `ui/atoms/` | One Streamlit primitive with our styling: badge, button, stat, notice. No business logic, no session state. |
| Molecules | `ui/molecules/` | A few atoms with one job: summary length control, keyword chips, failed URL row. Plain args only (`str`, `int`, `list`). |
| Organisms | `ui/organisms/` | Sections that know types from `core/models.py`: input panel (URL / text / CSV tabs), cluster card, article list, cluster scatter plot. |
| Templates | `ui/templates/` | Page layouts that take slots as callables (`header`, `sidebar`, `body`). No data. |
| Pages | `ui/pages/` | Read session state, call `ui/cached.py`, pass the results down. The only level that touches `st.session_state`. |

- Import only from lower levels. Never upward, never across the same level. `core/` never imports from `ui/`.
- One component per file. The file is snake_case and holds one function with the same name: `cluster_card.py` → `def cluster_card(...)`.
- Components render where they are called and return `None`, or the widget's value for inputs. Every widget takes a `key` argument so the same component can appear twice on a page.

### Variants

- A visual difference of the same component is a `variant` parameter typed as `Literal[...]`, not a new component.
- Name variant params consistently: `variant`, `size`, and domain ones like `status` (`Literal["ok", "failed"]`). Always give a default.
- No boolean style params (`is_primary`, `large=True`). Use a variant.
- Atoms and molecules don't decide where they sit. The caller places them with `st.columns` / `st.container`.
- Colors come from the theme in `.streamlit/config.toml` and from `ui/tokens.py` (cluster palette for plots). No hex literals anywhere else.
- Raw HTML/CSS (`unsafe_allow_html`) only inside atoms.

### State and caching

- Session state keys are constants in `ui/state.py`, read and written through its helpers. No string keys anywhere else.
- Slow work goes through `ui/cached.py`: `st.cache_resource` for models (embedding model, LLM client), `st.cache_data` for results (fetched pages, embeddings). `core/` stays free of caching so it is easy to test.
- Anything that takes more than a second shows progress (`st.status` or `st.progress`), per article where possible.

## Core

- Domain types are dataclasses in `core/models.py` (`Article`, `Summary`, `Cluster`, `ClusterResult`, ...). Modules pass these, not loose dicts. DataFrames are fine inside a module, not between modules.
- Every input path (URL, pasted text, CSV) returns the same `Article` type. Code after ingest doesn't know where an article came from.
- Expected failures (bad URL, paywall, empty text, missing CSV column) are returned as values with a message. Raise only on bugs.
- Every network call has a timeout.
- App code reads env vars only through `core/config.py`, never `os.environ` directly.
- LLM prompts used by the app live in `core/summarize/prompts.py`, not inline in function bodies, so revisions are easy to diff and log.
- Changing `core/models.py` affects every module: label the PR `contract`.

## Tests

- pytest in `tests/`, mirroring `core/` (`core/cluster/label.py` → `tests/cluster/test_label.py`).
- Tests never hit the network or an LLM. Mock fetches and use saved HTML/text in `tests/fixtures/`.
- Run `pytest` and `ruff check` before opening a PR.
- Bugs found while testing become issues labelled `bug`, with steps to reproduce and the input that caused it.

## Labels

| Label | Meaning |
|---|---|
| `role: product-owner` · `role: prompt-engineer` · `role: reviewer-tester` · `role: integrator` | Owning role |
| `P0` · `P1` · `P2` | Required feature or acceptance criterion · should ship · optional |
| `bug` | Found in testing. Include steps to reproduce |
| `contract` | Touches `core/models.py` |
| `blocked` | Waiting on something. Say what in a comment |

## Project board

Columns: `Todo` → `In Progress` → `In Review` → `Done`.

- Open a PR as soon as there is something to look at, and move the issue to **In Review**.
- Merging the PR with `Closes #N` closes the issue and moves it to **Done**.
