"""Tests for conditional graph routing."""

from insightflow.graph.router import route_after_scrape, route_after_search
from insightflow.state import initial_state


def test_route_after_search_with_urls():
    state = initial_state("test topic", "run1")
    state["urls"] = ["https://example.com"]
    assert route_after_search(state) == "scrape"


def test_route_after_search_no_urls_retry():
    state = initial_state("test topic", "run1")
    state["retry_count"] = 0
    assert route_after_search(state) == "retry_search"


def test_route_after_search_no_urls_exhausted():
    state = initial_state("test topic", "run1")
    state["retry_count"] = 99
    assert route_after_search(state) == "end_early"


def test_route_after_scrape_with_chunks():
    state = initial_state("test topic", "run1")
    state["extracted_chunks"] = [{"url": "https://x.com", "text": "content"}]
    assert route_after_scrape(state) == "extract"


def test_route_after_scrape_no_chunks_retry():
    state = initial_state("test topic", "run1")
    state["urls"] = ["https://example.com"]
    state["retry_count"] = 0
    assert route_after_scrape(state) == "retry_search"


def test_route_after_scrape_no_chunks_end():
    state = initial_state("test topic", "run1")
    state["urls"] = ["https://example.com"]
    state["retry_count"] = 99
    assert route_after_scrape(state) == "end_early"
