"""Tests for trace helpers."""

from insightflow.trace import summarize_partial, state_summary


def test_summarize_partial_urls():
    update = {"urls": ["https://a.com", "https://b.com"], "errors": ["warn"]}
    s = summarize_partial(update)
    assert s["urls_added"] == 2
    assert s["errors"] == ["warn"]


def test_state_summary():
    state = {
        "topic": "test",
        "search_queries": ["q1"],
        "urls": ["u1"],
        "validated_facts": [{"claim": "x"}],
        "memory": "hello",
        "final_report": "# Report",
    }
    s = state_summary(state)
    assert s["topic"] == "test"
    assert s["url_count"] == 1
    assert s["fact_count"] == 1
    assert s["has_final_report"] is True
