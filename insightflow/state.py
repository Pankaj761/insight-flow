"""
Shared LangGraph state — the "memory" of the entire research workflow.

CONCEPT: Structured state
  All nodes read/write the same ResearchState dict instead of passing ad-hoc variables.
  This mirrors production agents (Perplexity, copilots) where every step shares context.

CONCEPT: Reducers (Annotated[..., operator.add])
  Fields like search_queries use operator.add so new lists are MERGED, not replaced.
  Example: planner returns {"search_queries": ["q1"]}, search adds more — both stay in state.

See: docs/LEARNING_GUIDE.md §4
"""

import operator
from typing import Annotated, Any, TypedDict


class ResearchState(TypedDict, total=False):
    """
    TypedDict = typed schema for state keys (IDE autocomplete + clarity).

    Each graph node returns a partial dict; LangGraph merges it into this state.
    """

    # --- Input (set once at start) ---
    topic: str  # User's research question
    run_id: str  # Unique ID for outputs/ and RAG collection naming

    # --- Accumulating lists (reducer: append, don't overwrite) ---
    search_queries: Annotated[list[str], operator.add]  # From planner agent
    urls: Annotated[list[str], operator.add]  # Pages to scrape
    sources: Annotated[list[dict[str, Any]], operator.add]  # {url, title, snippet}
    extracted_chunks: Annotated[list[dict[str, Any]], operator.add]  # Scraped text
    validated_facts: Annotated[list[dict[str, Any]], operator.add]  # LLM-extracted claims

    # --- Single-value fields (last write wins) ---
    memory: str  # Rolling summary — CONCEPT: agent memory across steps
    retry_count: int  # Used by router to limit search/scrape retries
    errors: Annotated[list[str], operator.add]  # Non-fatal warnings collected along the way

    # --- Final outputs ---
    final_report: str  # Markdown for humans
    report_json: dict[str, Any]  # Structured JSON for APIs/downstream tools


def initial_state(topic: str, run_id: str) -> ResearchState:
    """Factory for a clean state before graph.invoke() — avoids missing keys."""
    return {
        "topic": topic,
        "run_id": run_id,
        "search_queries": [],
        "urls": [],
        "sources": [],
        "extracted_chunks": [],
        "validated_facts": [],
        "memory": "",
        "retry_count": 0,
        "errors": [],
        "final_report": "",
        "report_json": {},
    }
