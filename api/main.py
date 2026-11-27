from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="News Summarizer and Clusterer")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Serve the built Astro site (web/dist) when it exists. Mounted last so /api routes win.
WEB_DIST = Path(__file__).resolve().parent.parent / "web" / "dist"
if WEB_DIST.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")
