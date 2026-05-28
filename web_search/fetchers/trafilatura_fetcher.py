from __future__ import annotations

from urllib.parse import urlparse

import trafilatura

from web_search.config import SearchConfig
from web_search.fetchers.base import WebFetcher


class TrafilaturaFetcher(WebFetcher):

    def __init__(self, config: SearchConfig | None = None):
        self._config = config or SearchConfig()

    async def fetch(self, url: str, timeout: int = 15) -> str:
        downloaded = trafilatura.fetch_url(
            url, timeout=timeout, user_agent=self._config.user_agent
        )
        if downloaded is None:
            return ""
        result = trafilatura.extract(downloaded, include_tables=False, include_images=False)
        return result or ""

    def can_handle(self, url: str) -> bool:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https")
