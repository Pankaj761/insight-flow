"""
Graph node: Scrape — download pages and extract article text.

CONCEPT: Tool chain
  Search finds URLs → scrape fetches content → extract normalizes chunks.

Uses tools/scrape.py (httpx + trafilatura), not inline HTTP in this file.

Output: extracted_chunks — list of {url, title, text, chunk_id}
Router (graph/router.py) may send flow back to search if ALL scrapes fail.
"""

import logging

from insightflow.state import ResearchState
from insightflow.tools.scrape import scrape_urls

logger = logging.getLogger(__name__)


def scrape_node(state: ResearchState) -> dict:
    urls = state.get("urls") or []
    if not urls:
        return {"errors": ["No URLs to scrape"]}

    pages = scrape_urls(urls)
    successful = [p for p in pages if p.success]
    failed = [p for p in pages if not p.success]

    errors = [f"Scrape failed: {p.url} — {p.error}" for p in failed]

    if not successful:
        return {"errors": errors or ["All scrapes failed"]}

    chunks = [
        {
            "url": p.url,
            "title": p.title,
            "text": p.text,
            "chunk_id": f"{i}",
        }
        for i, p in enumerate(successful)
    ]

    return {"extracted_chunks": chunks, "errors": errors}
