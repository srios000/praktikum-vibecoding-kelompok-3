"""The only module that talks to the LLM server (SPEC.md section 6).

The server is any OpenAI-compatible API (Ollama, LM Studio, llama.cpp) set by LLM_BASE_URL and
LLM_MODEL. Every function here either returns a usable result or tells the caller to fall back:
`LLMError` means the server failed, `None` means the answer broke a rule.
"""

import json
import logging
import re
import urllib.request
from pathlib import Path
from urllib.error import HTTPError

from core.config import get_settings
from core.models import Article, Summary
from core.summarize.splitter import split_sentences

logger = logging.getLogger("uvicorn.error")
TIMEOUT_SECONDS = 60
PROMPTS = Path(__file__).parent / "prompts"
MAX_SHARE = 0.25
WORDS_PER_SENTENCE = 12
LANGUAGES = {"id": "Indonesian", "en": "English"}


class LLMError(Exception):
    """The server is not configured, unreachable, too slow, or answered with an error."""


def load_prompt(name: str) -> str:
    return (PROMPTS / f"{name}.txt").read_text(encoding="utf-8")


def auth_headers() -> dict:
    key = get_settings().llm_api_key
    return {"Authorization": f"Bearer {key}"} if key else {}


def post(url: str, payload: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **auth_headers()},
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)


def clean(text: str) -> str:
    """Remove leaked reasoning, labels, quotes and line breaks from a model answer."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = " ".join(text.split())
    text = re.sub(r"^(summary|ringkasan|name|nama)\s*:\s*", "", text, flags=re.IGNORECASE)
    return text.strip(" \"'*`“”")


def chat(prompt: str, max_tokens: int) -> str:
    """One deterministic answer. Thinking is switched off: it made calls 20 to 160 seconds long."""
    settings = get_settings()
    if not settings.llm_enabled:
        raise LLMError("LLM server is not configured")
    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.llm_model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "seed": 0,
        # Models that cannot switch thinking off (Gemini) spend part of the budget on it.
        "max_tokens": max_tokens + settings.llm_extra_tokens,
        "reasoning_effort": settings.llm_reasoning_effort,
    }
    try:
        data = post_dropping_unknown(url, payload, ("seed", "reasoning_effort"))
        return clean(data["choices"][0]["message"].get("content") or "")
    except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
        log_failure("chat", error)
        raise LLMError(f"{type(error).__name__}: {error}") from error


def post_dropping_unknown(url: str, payload: dict, optional: tuple[str, ...]) -> dict:
    """Post, and on a 400 drop the optional field the server rejects (Gemini has no seed)."""
    while True:
        try:
            return post(url, payload)
        except HTTPError as error:
            if error.code != 400:
                raise
            body = read_body(error)
            error.body = body
            left = [field for field in optional if field in payload]
            named = [field for field in left if field in body]
            if not left:
                raise
            del payload[(named or left)[-1]]


def read_body(error: HTTPError) -> str:
    try:
        return error.read().decode("utf-8", "replace")
    except OSError:
        return ""


def log_failure(where: str, error: Exception) -> None:
    body = ""
    if isinstance(error, HTTPError):
        body = getattr(error, "body", None) or read_body(error)
    logger.warning("LLM %s failed: %s %s %s", where, type(error).__name__, error, body[:500])


def is_available() -> bool:
    """True when the server is configured and answers its model list (for /api/health)."""
    settings = get_settings()
    if not settings.llm_enabled:
        return False
    try:
        url = settings.llm_base_url.rstrip("/") + "/models"
        request = urllib.request.Request(url, headers=auth_headers())
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status == 200
    except (OSError, ValueError) as error:
        log_failure("models", error)
        return False


def llm_summary(article: Article, n_sentences: int) -> Summary | None:
    """An abstractive summary that follows the length rule, or None so the caller falls back."""
    total = len(article.text.split())
    budget = int(MAX_SHARE * total)
    sentences = min(n_sentences, max(1, budget // WORDS_PER_SENTENCE))
    max_words = max(budget, WORDS_PER_SENTENCE)
    prompt = (
        load_prompt("summary")
        .replace("{language}", LANGUAGES.get(article.lang, "English"))
        .replace("{sentences}", str(sentences))
        .replace("{max_words}", str(max_words))
        .replace("{text}", article.text)  # last, so braces inside the article stay untouched
    )
    parts = split_sentences(chat(prompt, max_tokens=max_words * 3 + 30))
    used = sum(len(part.split()) for part in parts)
    if not 1 <= len(parts) <= n_sentences:
        return None
    if len(parts) > 1 and used > MAX_SHARE * total:
        return None
    return Summary(article_id=article.id, sentences=parts, method="llm", fell_back=False)


def llm_cluster_name(keywords: list[str], titles: list[str], lang: str) -> str | None:
    """A 2 to 4 word cluster name, or None so the caller keeps the keywords as the label."""
    prompt = (
        load_prompt("cluster_name")
        .replace("{language}", LANGUAGES.get(lang, "English"))
        .replace("{keywords}", ", ".join(keywords))
        .replace("{titles}", "; ".join(titles))
    )
    name = chat(prompt, max_tokens=24).rstrip(".,;:!")
    return name if 2 <= len(name.split()) <= 4 else None
