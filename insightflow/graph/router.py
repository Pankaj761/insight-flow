"""
Conditional routing — decide which node runs next based on state.

CONCEPT: Graph orchestration (branching)
  Unlike a linear script, LangGraph can loop (retry search) or exit early (no URLs).
  These functions return a STRING label; build.py maps labels → next node names.

CONCEPT: Retries
  retry_count + MAX_RETRIES prevents infinite loops when search/scrape keeps failing.
"""

from insightflow.config import get_settings
from insightflow.state import ResearchState


def route_after_search(state: ResearchState) -> str:
    """
    After search_node: do we have URLs to scrape?

    Returns:
      "scrape" — URLs found, continue pipeline
      "retry_search" — no URLs yet, retries left → increment_retry → search again
      "end_early" — gave up, write incomplete report
    """
    settings = get_settings()
    urls = state.get("urls") or []
    retry_count = state.get("retry_count", 0)

    if len(urls) == 0 and retry_count < settings.max_retries:
        return "retry_search"
    if len(urls) == 0:
        return "end_early"
    return "scrape"


def route_after_scrape(state: ResearchState) -> str:
    """
    After scrape_node: did we get any readable text?

    If URLs exist but all scrapes failed, retry search (maybe different results).
    """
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
    """Small node whose only job is bump retry_count before looping to search."""
    return {"retry_count": state.get("retry_count", 0) + 1}
