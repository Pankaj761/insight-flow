"""DuckDuckGo search tests."""

from unittest.mock import MagicMock, patch

from insightflow.tools.search import DuckDuckGoSearch, SearchResult


def test_duckduckgo_search_parses_results():
    """Unit test: verify result parsing without live network."""
    mock_items = [
        {
            "href": "https://example.com/article",
            "title": "Example Article",
            "body": "Some snippet text about the topic.",
        },
        {
            "link": "https://example.org/page",
            "title": "Another Page",
            "body": "More content here.",
        },
    ]

    mock_ddgs = MagicMock()
    mock_ddgs.__enter__.return_value = mock_ddgs
    mock_ddgs.text.return_value = iter(mock_items)

    with patch("duckduckgo_search.DDGS", return_value=mock_ddgs):
        provider = DuckDuckGoSearch()
        results = provider.search("test query", max_results=5)

    assert len(results) == 2
    assert results[0] == SearchResult(
        url="https://example.com/article",
        title="Example Article",
        snippet="Some snippet text about the topic.",
    )
    mock_ddgs.text.assert_called_once_with(
        "test query", max_results=5, backend="html"
    )


def test_duckduckgo_search_skips_empty_urls():
    mock_items = [{"href": "", "title": "No URL", "body": "text"}]
    mock_ddgs = MagicMock()
    mock_ddgs.__enter__.return_value = mock_ddgs
    mock_ddgs.text.return_value = iter(mock_items)

    with patch("duckduckgo_search.DDGS", return_value=mock_ddgs):
        results = DuckDuckGoSearch().search("query", max_results=3)

    assert len(results) == 0
