#!/usr/bin/env python3
"""
Example 01 — Search tool only (no LLM, no graph).

CONCEPT: Tool orchestration
  The search layer returns URLs + snippets. The graph's search_node wraps this.

Run:
  python examples/01_search_only.py
  python examples/01_search_only.py "India jet engine manufacturing"
"""

import sys

from insightflow.tools.search import get_search_provider


def main() -> None:
    query = sys.argv[1] if len(sys.argv) > 1 else "Python programming language"
    print(f"Search provider: (from .env SEARCH_PROVIDER)")
    print(f"Query: {query}\n")

    provider = get_search_provider()
    results = provider.search(query, max_results=15)

    if not results:
        print("No results. Try another query or check network / API keys.")
        return

    for i, r in enumerate(results, 1):
        print(f"{i}. {r.title or '(no title)'}")
        print(f"   {r.url}")
        print(f"   {r.snippet[:120]}..." if len(r.snippet) > 120 else f"   {r.snippet}")
        print()


if __name__ == "__main__":
    main()
