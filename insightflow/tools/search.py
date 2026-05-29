"""Web search providers: Tavily, Serper, DuckDuckGo."""

from dataclasses import dataclass
from typing import Literal, Protocol

import httpx

from insightflow.config import Settings, get_settings


@dataclass
class SearchResult:
    url: str
    title: str
    snippet: str


class SearchProvider(Protocol):
    def search(self, query: str, max_results: int = 5) -> list[SearchResult]: ...


class TavilySearch:
    def __init__(self, api_key: str):
        self._api_key = api_key

    def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        from tavily import TavilyClient

        client = TavilyClient(api_key=self._api_key)
        response = client.search(query=query, max_results=max_results)
        results: list[SearchResult] = []
        for item in response.get("results", []):
            url = item.get("url", "")
            if url:
                results.append(
                    SearchResult(
                        url=url,
                        title=item.get("title", ""),
                        snippet=item.get("content", "")[:500],
                    )
                )
        return results


class SerperSearch:
    def __init__(self, api_key: str):
        self._api_key = api_key

    def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        with httpx.Client(timeout=30) as client:
            resp = client.post(
                "https://google.serper.dev/search",
                headers={"X-API-KEY": self._api_key, "Content-Type": "application/json"},
                json={"q": query, "num": max_results},
            )
            resp.raise_for_status()
            data = resp.json()

        results: list[SearchResult] = []
        for item in data.get("organic", [])[:max_results]:
            url = item.get("link", "")
            if url:
                results.append(
                    SearchResult(
                        url=url,
                        title=item.get("title", ""),
                        snippet=item.get("snippet", ""),
                    )
                )
        return results


class DuckDuckGoSearch:
    def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        from duckduckgo_search import DDGS

        results: list[SearchResult] = []
        with DDGS() as ddgs:
            for item in ddgs.text(query, max_results=max_results, backend="html"):
                url = item.get("href") or item.get("link", "")
                if url:
                    results.append(
                        SearchResult(
                            url=url,
                            title=item.get("title", ""),
                            snippet=item.get("body", "")[:500],
                        )
                    )
        return results


def get_search_provider(
    provider: Literal["tavily", "serper", "duckduckgo"] | None = None,
    settings: Settings | None = None,
) -> SearchProvider:
    settings = settings or get_settings()
    provider = provider or settings.search_provider

    if provider == "tavily":
        if not settings.tavily_api_key:
            raise ValueError("TAVILY_API_KEY required for tavily search provider")
        return TavilySearch(settings.tavily_api_key)

    if provider == "serper":
        if not settings.serper_api_key:
            raise ValueError("SERPER_API_KEY required for serper search provider")
        return SerperSearch(settings.serper_api_key)

    return DuckDuckGoSearch()
