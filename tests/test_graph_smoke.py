"""Smoke tests for graph compilation and node wiring."""

from unittest.mock import MagicMock

from insightflow.graph.build import build_research_graph
from insightflow.graph.router import increment_retry
from insightflow.nodes.extract_node import extract_node
from insightflow.nodes.planner import _fallback_queries
from insightflow.state import initial_state
from insightflow.tools.search import DuckDuckGoSearch


def test_fallback_queries():
    queries = _fallback_queries("jet engines")
    assert len(queries) >= 3
    assert any("jet engines" in q for q in queries)


def test_increment_retry():
    state = initial_state("topic", "run1")
    state["retry_count"] = 1
    result = increment_retry(state)
    assert result["retry_count"] == 2


def test_extract_node_normalizes():
    state = initial_state("topic", "run1")
    state["extracted_chunks"] = [
        {"url": "https://a.com", "title": "A", "text": "Some content here." * 10}
    ]
    result = extract_node(state)
    assert len(result["extracted_chunks"]) == 1
    assert result["extracted_chunks"][0]["word_count"] > 0


def test_graph_compiles():
    mock_llm = MagicMock()
    graph = build_research_graph(
        mock_llm,
        search_provider=DuckDuckGoSearch(),
        provider_name="duckduckgo",
    )
    assert graph is not None
    assert hasattr(graph, "invoke")
