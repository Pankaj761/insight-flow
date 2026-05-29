"""
LLM and embedding factory — swap providers without changing graph code.

CONCEPT: Provider abstraction
  Nodes depend on BaseChatModel, not Groq/Ollama directly.
  Switch via LLM_PROVIDER env or CLI --llm flag.

CONCEPT: Embeddings vs chat
  Chat models generate text; embedding models turn text into vectors for RAG.
  We use Ollama for embeddings (local, free) even when chat uses Groq.
"""

from typing import Literal

from langchain_core.language_models import BaseChatModel
from langchain_core.embeddings import Embeddings
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama, OllamaEmbeddings

from insightflow.config import Settings, get_settings


def get_llm(
    provider: Literal["groq", "ollama"] | None = None,
    settings: Settings | None = None,
) -> BaseChatModel:
    """
    Return a LangChain chat model.

    temperature=0.2: slightly creative but mostly factual (good for research).
    """
    settings = settings or get_settings()
    provider = provider or settings.llm_provider

    if provider == "groq":
        if not settings.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY is required when LLM_PROVIDER=groq. Set it in .env"
            )
        return ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=0.2,
        )

    # Ollama runs on your machine — no API key, good for learning/offline
    return ChatOllama(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        temperature=0.2,
    )


def get_embeddings(settings: Settings | None = None) -> Embeddings:
    """
    Vectors for RAG (tools/rag.py).

    Requires: ollama pull nomic-embed-text
    """
    settings = settings or get_settings()
    return OllamaEmbeddings(
        base_url=settings.ollama_base_url,
        model=settings.ollama_embed_model,
    )
