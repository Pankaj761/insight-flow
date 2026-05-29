#!/usr/bin/env python3
"""
Example 02 — Scrape one URL (no LLM, no graph).

CONCEPT: Scraper tool
  Turns HTML into clean article text for the LLM (via trafilatura).

Run:
  python examples/02_scrape_one_url.py
  python examples/02_scrape_one_url.py https://en.wikipedia.org/wiki/Jet_engine
"""

import sys

from insightflow.tools.scrape import scrape_url


def main() -> None:
    url = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "https://en.wikipedia.org/wiki/Jet_engine"
    )
    print(f"Scraping: {url}\n")

    page = scrape_url(url)
    print(f"Success: {page.success}")
    print(f"Title:   {page.title}")
    if page.error:
        print(f"Error:   {page.error}")
    if page.success:
        words = len(page.text.split())
        print(f"Words:   {words}")
        print("\n--- First 500 characters ---")
        print(page.text[:500])
        print("...")


if __name__ == "__main__":
    main()
