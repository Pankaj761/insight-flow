"""
Graph node: Search — run planner queries through the search tool.

CONCEPT: Tool orchestration
  Node calls SearchProvider.search() — same code regardless of Tavily/Serper/DDG.

CONCEPT: Deduplication + caps
  seen_urls avoids duplicates across queries; MAX_URLS limits scrape cost/time.

Input:  search_queries (or auto-fallback from topic)
Output: urls, sources
"""

import logging
from typing import Literal

from insightflow.config import get_settings
from insightflow.state import ResearchState
from insightflow.tools.search import SearchProvider, get_search_provider

logger = logging.getLogger(__name__)


def search_node(
    state: ResearchState,
    search_provider: SearchProvider | None = None,
    provider_name: Literal["tavily", "serper", "duckduckgo"] | None = None,
) -> dict:
    settings = get_settings()
    provider = search_provider or get_search_provider(provider_name)

    queries = state.get("search_queries") or []
    if not queries:
        # Safety net if planner was skipped or returned empty
        topic = state.get("topic", "")
        queries = [
            f"{topic} challenges",
            f"{topic} latest news",
        ]

    seen_urls: set[str] = set(state.get("urls") or [])
    new_urls: list[str] = []
    new_sources: list[dict] = []

    per_query = max(2, settings.max_urls // max(len(queries), 1))

    for query in queries:
        if len(seen_urls) >= settings.max_urls:
            break
        try:
            results = provider.search(query, max_results=per_query)
        except Exception as exc:
            logger.warning("Search failed for query '%s': %s", query, exc)
            continue

        for result in results:
            if result.url in seen_urls:
                continue
            if len(seen_urls) >= settings.max_urls:
                break
            seen_urls.add(result.url)
            new_urls.append(result.url)
            new_sources.append(
                {
                    "url": result.url,
                    "title": result.title,
                    "snippet": result.snippet,
                }
            )

    if not new_urls:
        return {"errors": ["No URLs found from search"]}

    return {"urls": new_urls, "sources": new_sources}
