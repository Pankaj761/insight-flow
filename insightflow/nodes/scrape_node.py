"""Scrape node: fetch content from discovered URLs."""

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
