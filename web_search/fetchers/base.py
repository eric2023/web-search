from __future__ import annotations

from abc import ABC, abstractmethod


class WebFetcher(ABC):

    @abstractmethod
    async def fetch(self, url: str, timeout: int = 15) -> str:
        """抓取URL并返回正文文本。"""

    @abstractmethod
    def can_handle(self, url: str) -> bool:
        """判断是否能处理该URL。"""
