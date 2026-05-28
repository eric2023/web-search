from __future__ import annotations

from duckduckgo_search import AsyncDDGS

from web_search.models import SearchResult
from web_search.providers.base import SearchProvider


class DuckDuckGoProvider(SearchProvider):

    async def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        async with AsyncDDGS() as ddgs:
            raw = await ddgs.atext(query, max_results=max_results)
        return [
            SearchResult(
                title=item.get("title", ""),
                url=item.get("href", ""),
                snippet=item.get("body", ""),
            )
            for item in raw
        ]
