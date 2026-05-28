from __future__ import annotations

import asyncio

from web_search.config import SearchConfig
from web_search.engine import SearchAndExtractEngine
from web_search.fetchers.playwright_fetcher import PlaywrightFetcher
from web_search.fetchers.trafilatura_fetcher import TrafilaturaFetcher
from web_search.fetchers.base import WebFetcher
from web_search.models import (
    ExtractedResult,
    FetchProgress,
    ProgressCallback,
    SearchResult,
)
from web_search.providers.base import SearchProvider
from web_search.providers.duckduckgo import DuckDuckGoProvider

__all__ = [
    "search_and_extract",
    "search_and_extract_sync",
    "search",
    "search_sync",
    "fetch_url",
    "fetch_url_sync",
    "SearchConfig",
    "SearchResult",
    "ExtractedResult",
    "FetchProgress",
    "ProgressCallback",
    "SearchProvider",
    "WebFetcher",
    "create_engine",
]


def create_engine(config: SearchConfig | None = None) -> SearchAndExtractEngine:
    config = config or SearchConfig()
    return SearchAndExtractEngine(
        provider=DuckDuckGoProvider(),
        primary_fetcher=TrafilaturaFetcher(config),
        fallback_fetcher=PlaywrightFetcher(headless=config.headless, config=config),
        config=config,
    )


async def search_and_extract(
    query: str,
    on_progress: ProgressCallback | None = None,
    config: SearchConfig | None = None,
) -> list[ExtractedResult]:
    engine = create_engine(config)
    return await engine.run(query, on_progress=on_progress)


def search_and_extract_sync(
    query: str,
    on_progress: ProgressCallback | None = None,
    config: SearchConfig | None = None,
) -> list[ExtractedResult]:
    return asyncio.run(search_and_extract(query, on_progress=on_progress, config=config))


async def search(
    query: str,
    max_results: int = 10,
    config: SearchConfig | None = None,
) -> list[SearchResult]:
    config = config or SearchConfig()
    provider = DuckDuckGoProvider()
    return await provider.search(query, max_results=max_results)


def search_sync(
    query: str,
    max_results: int = 10,
    config: SearchConfig | None = None,
) -> list[SearchResult]:
    return asyncio.run(search(query, max_results=max_results, config=config))


async def fetch_url(
    url: str,
    timeout: int = 15,
    config: SearchConfig | None = None,
) -> str:
    from web_search.extractor import Extractor

    config = config or SearchConfig()
    fetcher = TrafilaturaFetcher(config)
    content = await fetcher.fetch(url, timeout)
    if not content or Extractor.is_too_short(content, config.min_content_length):
        pw = PlaywrightFetcher(headless=config.headless, config=config)
        content = await pw.fetch(url, timeout)
    if content:
        content = Extractor.truncate(content, config.max_content_length)
        content = Extractor.clean(content)
    return content


def fetch_url_sync(
    url: str,
    timeout: int = 15,
    config: SearchConfig | None = None,
) -> str:
    return asyncio.run(fetch_url(url, timeout=timeout, config=config))
