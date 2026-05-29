"""Fetch URLs and extract readable article text."""

import logging
from dataclasses import dataclass

import httpx
import trafilatura

from insightflow.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class ScrapedPage:
    url: str
    title: str
    text: str
    success: bool
    error: str = ""


def _is_pdf(url: str) -> bool:
    return url.lower().rstrip("/").endswith(".pdf")


def scrape_url(url: str, timeout: int | None = None) -> ScrapedPage:
    """Fetch a single URL and extract main text content."""
    settings = get_settings()
    timeout = timeout or settings.scrape_timeout

    if _is_pdf(url):
        return ScrapedPage(
            url=url, title="", text="", success=False, error="PDF skipped in v1"
        )

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (compatible; InsightFlow/0.1; +https://github.com/insightflow)"
        ),
    }

    try:
        with httpx.Client(
            timeout=timeout, follow_redirects=True, headers=headers
        ) as client:
            response = client.get(url)
            response.raise_for_status()
            html = response.text
    except Exception as exc:
        logger.warning("Scrape failed for %s: %s", url, exc)
        return ScrapedPage(url=url, title="", text="", success=False, error=str(exc))

    extracted = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=True,
        url=url,
    )
    metadata = trafilatura.extract_metadata(html, default_url=url)
    title = metadata.title if metadata and metadata.title else url

    if not extracted or len(extracted.strip()) < 100:
        return ScrapedPage(
            url=url,
            title=title,
            text="",
            success=False,
            error="Insufficient text extracted",
        )

    return ScrapedPage(url=url, title=title, text=extracted.strip(), success=True)


def scrape_urls(urls: list[str], timeout: int | None = None) -> list[ScrapedPage]:
    """Scrape multiple URLs sequentially."""
    return [scrape_url(u, timeout=timeout) for u in urls]
