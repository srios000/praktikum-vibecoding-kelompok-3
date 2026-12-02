"""URL input. The download step is a separate function so tests can replace it."""

import re
import urllib.request
from urllib.error import HTTPError
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from core.ingest.lang import detect_lang
from core.ingest.text import MIN_WORDS
from core.models import Article, Failure

TIMEOUT_SECONDS = 10

# Credit lines such as "Penulis: Budi Editor: Ani" that news sites put inside the article.
CREDIT_LABELS = r"(?:Penulis|Editor|Penyelaras Bahasa|Reporter|Fotografer|Videografer|Baca juga)"
CREDIT_START = re.compile(rf"^{CREDIT_LABELS}\s*:", re.IGNORECASE)
CREDIT_TAIL = re.compile(rf"(?:\s+{CREDIT_LABELS}\s*:[^:.!?]*?)+\s*$", re.IGNORECASE)


def default_download(url: str, timeout: float) -> tuple[int, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "news-summarizer/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", errors="replace")
    except HTTPError as error:
        return error.code, ""


def extract(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    heading = soup.find("h1") or soup.find("title")
    title = heading.get_text(" ", strip=True) if heading else ""
    scope = soup.find("article") or soup
    paragraphs = (p.get_text(" ", strip=True) for p in scope.find_all("p"))
    kept = (strip_credits(p) for p in paragraphs if not CREDIT_START.match(p))
    return title, " ".join(p for p in kept if p).strip()


def strip_credits(paragraph: str) -> str:
    """Drop a credit line that follows the last sentence of a paragraph."""
    return CREDIT_TAIL.sub("", paragraph).strip()


def fetch_urls(urls: list[str], download=None) -> tuple[list[Article], list[Failure]]:
    download = download or default_download
    articles: list[Article] = []
    failures: list[Failure] = []
    for url in dict.fromkeys(u.strip() for u in urls if u.strip()):
        try:
            status, html = download(url, TIMEOUT_SECONDS)
        except TimeoutError:
            failures.append(Failure(url, "Request timed out"))
            continue
        except Exception as error:
            failures.append(Failure(url, f"Download failed: {type(error).__name__}"))
            continue
        if status == 403:
            failures.append(Failure(url, "Page returned 403 (site blocks scraping)"))
        elif status >= 400:
            failures.append(Failure(url, f"Page returned {status}"))
        else:
            title, text = extract(html)
            if not text:
                failures.append(Failure(url, "No article text found"))
            elif len(text.split()) < MIN_WORDS:
                failures.append(Failure(url, "Text too short to summarize"))
            else:
                host = (urlparse(url).hostname or "").removeprefix("www.")
                articles.append(
                    Article(
                        id=f"a{len(articles) + 1}",
                        title=title or url,
                        text=text,
                        url=url,
                        source=host,
                        published_at=None,
                        lang=detect_lang(text),
                    )
                )
    return articles, failures
