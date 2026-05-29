"""Shared LangGraph state with reducers for accumulating findings."""

import operator
from typing import Annotated, Any, TypedDict


class ResearchState(TypedDict, total=False):
    """State passed between all graph nodes."""

    topic: str
    run_id: str

    search_queries: Annotated[list[str], operator.add]
    urls: Annotated[list[str], operator.add]
    sources: Annotated[list[dict[str, Any]], operator.add]
    extracted_chunks: Annotated[list[dict[str, Any]], operator.add]
    validated_facts: Annotated[list[dict[str, Any]], operator.add]

    memory: str
    retry_count: int
    errors: Annotated[list[str], operator.add]

    final_report: str
    report_json: dict[str, Any]


def initial_state(topic: str, run_id: str) -> ResearchState:
    """Create a fresh state dict for a new research run."""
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
