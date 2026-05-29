"""
Application configuration from environment variables.

CONCEPT: Twelve-factor / pydantic-settings
  Secrets (API keys) and toggles (provider names) live in .env, not hardcoded.
  Same code runs locally (Ollama + DuckDuckGo) or in production (Groq + Tavily).

Why lru_cache on get_settings(): load .env once per process, not on every node call.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Maps env vars to typed Python fields. See .env.example for all options."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # Ignore unknown env vars (safe for shared .env files)
    )

    # API keys — never commit .env (see .gitignore)
    groq_api_key: str = ""
    tavily_api_key: str = ""
    serper_api_key: str = ""

    # LLM: cloud (fast) vs local (private, no key)
    llm_provider: Literal["groq", "ollama"] = "groq"
    groq_model: str = "llama-3.3-70b-versatile"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b-instruct-q4_K_M"
    ollama_embed_model: str = "nomic-embed-text"  # For RAG embeddings only

    # Search: swap provider without changing graph code (strategy pattern)
    search_provider: Literal["tavily", "serper", "duckduckgo"] = "duckduckgo"
    max_urls: int = 8  # Cap cost/latency per research run
    max_retries: int = 2  # Router loops back to search at most this many times
    scrape_timeout: int = 15  # Seconds per HTTP fetch
    output_dir: str = "./outputs"


@lru_cache
def get_settings() -> Settings:
    return Settings()
