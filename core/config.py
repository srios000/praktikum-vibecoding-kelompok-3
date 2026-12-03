"""Settings from environment variables. The only module that reads os.environ."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    llm_base_url: str
    llm_model: str
    llm_api_key: str = ""
    llm_reasoning_effort: str = "none"
    llm_extra_tokens: int = 0
    llm_concurrency: int = 1

    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_base_url and self.llm_model)


def get_settings() -> Settings:
    return Settings(
        llm_base_url=os.getenv("LLM_BASE_URL", ""),
        llm_model=os.getenv("LLM_MODEL", ""),
        llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
        llm_reasoning_effort=os.getenv("LLM_REASONING_EFFORT", "none"),
        llm_extra_tokens=int(os.getenv("LLM_EXTRA_TOKENS", "0") or 0),
        llm_concurrency=int(os.getenv("LLM_CONCURRENCY", "1") or 1),
    )
