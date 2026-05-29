"""Application settings loaded from environment."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    groq_api_key: str = ""
    tavily_api_key: str = ""
    serper_api_key: str = ""

    llm_provider: Literal["groq", "ollama"] = "groq"
    groq_model: str = "llama-3.3-70b-versatile"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b-instruct-q4_K_M"
    ollama_embed_model: str = "nomic-embed-text"

    search_provider: Literal["tavily", "serper", "duckduckgo"] = "duckduckgo"
    max_urls: int = 8
    max_retries: int = 2
    scrape_timeout: int = 15
    output_dir: str = "./outputs"


@lru_cache
def get_settings() -> Settings:
    return Settings()
