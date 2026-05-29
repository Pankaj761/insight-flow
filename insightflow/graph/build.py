"""Compile the LangGraph research workflow."""

from functools import partial
from typing import Literal

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, StateGraph

from insightflow.graph.router import (
    increment_retry,
    route_after_scrape,
    route_after_search,
)
from insightflow.nodes.extract_node import extract_node
from insightflow.nodes.planner import planner_node
from insightflow.nodes.rag_node import rag_node
from insightflow.nodes.report_node import report_node
from insightflow.nodes.scrape_node import scrape_node
from insightflow.nodes.search_node import search_node
from insightflow.nodes.summarize_node import summarize_node
from insightflow.nodes.validate_node import validate_node
from insightflow.state import ResearchState
from insightflow.tools.search import SearchProvider


def _end_early_node(state: ResearchState) -> dict:
    errors = list(state.get("errors") or [])
    if not state.get("urls"):
        errors.append("Research ended: no URLs found after retries")
    elif not state.get("extracted_chunks"):
        errors.append("Research ended: no content extracted after retries")
    report = state.get("final_report") or (
        f"# Research incomplete\n\nTopic: {state.get('topic', '')}\n\n"
        + "\n".join(f"- {e}" for e in errors)
    )
    return {
        "errors": errors,
        "final_report": report,
        "report_json": state.get("report_json") or {"status": "incomplete", "errors": errors},
    }


def build_research_graph(
    llm: BaseChatModel,
    search_provider: SearchProvider | None = None,
    provider_name: Literal["tavily", "serper", "duckduckgo"] | None = None,
):
    """Build and compile the research StateGraph."""
    workflow = StateGraph(ResearchState)

    workflow.add_node("planner", partial(planner_node, llm=llm))
    workflow.add_node(
        "search",
        partial(
            search_node,
            search_provider=search_provider,
            provider_name=provider_name,
        ),
    )
    workflow.add_node("increment_retry", increment_retry)
    workflow.add_node("scrape", scrape_node)
    workflow.add_node("extract", extract_node)
    workflow.add_node("validate", partial(validate_node, llm=llm))
    workflow.add_node("rag", rag_node)
    workflow.add_node("summarize", partial(summarize_node, llm=llm))
    workflow.add_node("report", partial(report_node, llm=llm))
    workflow.add_node("end_early", _end_early_node)

    workflow.set_entry_point("planner")
    workflow.add_edge("planner", "search")

    workflow.add_conditional_edges(
        "search",
        route_after_search,
        {
            "retry_search": "increment_retry",
            "scrape": "scrape",
            "end_early": "end_early",
        },
    )
    workflow.add_edge("increment_retry", "search")

    workflow.add_conditional_edges(
        "scrape",
        route_after_scrape,
        {
            "retry_search": "increment_retry",
            "extract": "extract",
            "end_early": "end_early",
        },
    )

    workflow.add_edge("extract", "validate")
    workflow.add_edge("validate", "rag")
    workflow.add_edge("rag", "summarize")
    workflow.add_edge("summarize", "report")
    workflow.add_edge("report", END)
    workflow.add_edge("end_early", END)

    return workflow.compile()
