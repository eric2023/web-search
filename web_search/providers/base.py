from __future__ import annotations

from abc import ABC, abstractmethod

from web_search.models import SearchResult


class SearchProvider(ABC):

    @abstractmethod
    async def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        """搜索并返回结果列表。"""
