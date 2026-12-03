import logging
import threading
import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from api.combined import combined_summaries
from api.schemas import MAX_ARTICLES, Health, ProcessRequest, RunResult, RunSettings
from core.config import get_settings
from core.ingest import parse_csv, parse_texts

logger = logging.getLogger("uvicorn.error")


def warm_up() -> None:
    """Load the embedding model once, so the first real request doesn't wait for it."""
    try:
        from core.cluster.embed import embed

        embed(["warm up"])
        logger.info("Embedding model loaded")
    except Exception:  # the app still works; the first request loads the model instead
        logger.exception("Embedding model warm-up failed")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # A background thread, so the server answers (and serves the page) while the model loads.
    threading.Thread(target=warm_up, name="warm-up", daemon=True).start()
    yield


app = FastAPI(title="News Summarizer and Clusterer", lifespan=lifespan)


def get_pipeline() -> Callable[..., Any]:
    """core.pipeline.run, imported on first use so the API starts before core/ is complete."""
    try:
        from core.pipeline import run
    except ImportError as error:
        raise HTTPException(503, "The processing pipeline is not available yet") from error
    return run


@dataclass
class Batch:
    urls: list[str]
    texts: list[str]
    csv_bytes: bytes | None
    settings: RunSettings


async def read_batch(request: Request) -> Batch:
    """Validates the request (422) and the batch size (400) before the pipeline is loaded."""
    body, csv_bytes = await read_body(request)
    urls = [u for u in body.urls if u.strip()]
    texts = [t for t in body.texts if t.strip()]

    count = count_articles(urls, texts, csv_bytes)
    if count == 0:
        raise HTTPException(400, "Add at least one URL, pasted article or CSV file")
    if count > MAX_ARTICLES:
        raise HTTPException(
            400, f"Too many articles: {count}. The limit is {MAX_ARTICLES} per batch."
        )
    return Batch(urls, texts, csv_bytes, body.settings)


async def read_body(request: Request) -> tuple[ProcessRequest, bytes | None]:
    csv_bytes = None
    if request.headers.get("content-type", "").startswith("multipart/form-data"):
        form = await request.form()
        raw = form.get("payload") or "{}"
        upload = form.get("csv")
        if upload is not None and not isinstance(upload, str):
            csv_bytes = await upload.read() or None
    else:
        raw = await request.body() or b"{}"
    try:
        return ProcessRequest.model_validate_json(raw), csv_bytes
    except ValidationError as error:
        raise RequestValidationError(error.errors(include_url=False)) from error


def count_articles(urls: list[str], texts: list[str], csv_bytes: bytes | None) -> int:
    """Inputs in the batch, counted the way core/ingest splits them (successes and failures)."""
    count = len(set(u.strip() for u in urls))
    for raw in texts:
        articles, failures = parse_texts(raw)
        count += len(articles) + len(failures)
    if csv_bytes:
        articles, failures = parse_csv(csv_bytes)
        count += len(articles) + len(failures)
    return count


@app.get("/api/health", response_model=Health)
def health() -> dict[str, Any]:
    return {"status": "ok", "llm": get_settings().llm_enabled}


@app.post(
    "/api/process",
    response_model=RunResult,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {"schema": {"$ref": "#/components/schemas/ProcessRequest"}},
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["payload"],
                        "properties": {
                            "payload": {
                                "type": "string",
                                "description": "ProcessRequest as a JSON string",
                            },
                            "csv": {"type": "string", "format": "binary"},
                        },
                    }
                },
            },
        }
    },
)
async def process(
    batch: Annotated[Batch, Depends(read_batch)],
    run: Annotated[Callable[..., Any], Depends(get_pipeline)],
) -> dict[str, Any]:
    """Takes JSON, or multipart with the same JSON in `payload` and the file in `csv`."""
    start = time.perf_counter()
    result = await run_in_threadpool(
        run,
        urls=batch.urls,
        texts=batch.texts,
        csv_bytes=batch.csv_bytes,
        summary_sentences=batch.settings.summary_sentences,
        summary_method=batch.settings.summary_method,
        k=batch.settings.k,
    )
    data = asdict(result)
    data["cluster_summaries"] = await run_in_threadpool(
        combined_summaries,
        result,
        batch.settings.summary_sentences,
        batch.settings.summary_method,
    )
    data["seconds"] = max(result.seconds, time.perf_counter() - start)
    return data


def openapi() -> dict[str, Any]:
    """Default schema plus ProcessRequest, which the route reads by hand (JSON or multipart)."""
    if app.openapi_schema is None:
        schema = get_openapi(title=app.title, version=app.version, routes=app.routes)
        request = ProcessRequest.model_json_schema(ref_template="#/components/schemas/{model}")
        components = schema["components"]["schemas"]
        components.update(request.pop("$defs", {}))
        components["ProcessRequest"] = request
        app.openapi_schema = schema
    return app.openapi_schema


app.openapi = openapi

# Serve the built Astro site (web/dist) when it exists. Mounted last so /api routes win.
WEB_DIST = Path(__file__).resolve().parent.parent / "web" / "dist"
if WEB_DIST.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")
