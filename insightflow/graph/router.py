"""Conditional routing for the research workflow graph."""

from insightflow.config import get_settings
from insightflow.state import ResearchState


def route_after_search(state: ResearchState) -> str:
    """Route after search: retry if no URLs, else scrape."""
    settings = get_settings()
    urls = state.get("urls") or []
    retry_count = state.get("retry_count", 0)

    if len(urls) == 0 and retry_count < settings.max_retries:
        return "retry_search"
    if len(urls) == 0:
        return "end_early"
    return "scrape"


def route_after_scrape(state: ResearchState) -> str:
    """Route after scrape: retry search if all failed, else extract."""
    settings = get_settings()
    chunks = state.get("extracted_chunks") or []
    urls = state.get("urls") or []
    retry_count = state.get("retry_count", 0)

    if not chunks and urls and retry_count < settings.max_retries:
        return "retry_search"
    if not chunks:
        return "end_early"
    return "extract"


def increment_retry(state: ResearchState) -> dict:
    """Bump retry counter before looping back to search."""
    return {"retry_count": state.get("retry_count", 0) + 1}
