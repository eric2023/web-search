from __future__ import annotations

import asyncio
import logging
import time

from web_search.config import SearchConfig
from web_search.extractor import Extractor
from web_search.fetchers.base import WebFetcher
from web_search.models import (
    ExtractedResult,
    FetchProgress,
    ProgressCallback,
    SearchResult,
)
from web_search.providers.base import SearchProvider

logger = logging.getLogger(__name__)


class SearchAndExtractEngine:

    def __init__(
        self,
        provider: SearchProvider,
        primary_fetcher: WebFetcher,
        fallback_fetcher: WebFetcher | None = None,
        config: SearchConfig | None = None,
    ):
        self._provider = provider
        self._primary = primary_fetcher
        self._fallback = fallback_fetcher
        self._config = config or SearchConfig()

    async def run(
        self,
        query: str,
        on_progress: ProgressCallback | None = None,
    ) -> list[ExtractedResult]:
        search_results = await self._provider.search(query, self._config.max_results)
        if not search_results:
            return []

        # Phase 1: parallel primary fetch
        tasks = [
            _fetch_single(
                index=i, total=len(search_results),
                search_result=r,
                fetcher=self._primary,
                config=self._config,
                on_progress=on_progress,
            )
            for i, r in enumerate(search_results)
        ]
        phase1_results = await asyncio.gather(*tasks, return_exceptions=True)

        extracted: list[ExtractedResult] = []
        fallback_items: list[tuple[int, SearchResult]] = []

        for i, item in enumerate(phase1_results):
            if isinstance(item, Exception):
                fallback_items.append((i, search_results[i]))
            elif item is None:
                fallback_items.append((i, search_results[i]))
            else:
                result, _ = item
                extracted.append(result)

        # Phase 2: serial fallback
        if fallback_items and self._fallback:
            for index, sr in fallback_items:
                _report_progress(
                    index, len(search_results), sr,
                    status="fallback", fetcher=self._fallback.__class__.__name__,
                    on_progress=on_progress,
                )
                try:
                    start = time.monotonic()
                    content = await self._fallback.fetch(sr.url, self._config.timeout)
                    elapsed = int((time.monotonic() - start) * 1000)
                    if content and not Extractor.is_too_short(content, self._config.min_content_length):
                        content = Extractor.truncate(content, self._config.max_content_length)
                        content = Extractor.clean(content)
                        _report_progress(
                            index, len(search_results), sr,
                            status="done", fetcher=self._fallback.__class__.__name__,
                            content_length=len(content), on_progress=on_progress,
                        )
                        extracted.append(ExtractedResult(
                            url=sr.url, title=sr.title, content=content,
                            fetcher="playwright", fetch_time_ms=elapsed,
                        ))
                    else:
                        _report_progress(
                            index, len(search_results), sr,
                            status="error", fetcher=self._fallback.__class__.__name__,
                            error="fallback content too short",
                            on_progress=on_progress,
                        )
                except Exception as e:
                    _report_progress(
                        index, len(search_results), sr,
                        status="error", fetcher=self._fallback.__class__.__name__,
                        error=str(e), on_progress=on_progress,
                    )

        return extracted


async def _fetch_single(
    index: int,
    total: int,
    search_result: SearchResult,
    fetcher: WebFetcher,
    config: SearchConfig,
    on_progress: ProgressCallback | None = None,
) -> tuple[ExtractedResult | None, bool]:
    url = search_result.url
    _report_progress(index, total, search_result, status="fetching",
                     fetcher=fetcher.__class__.__name__, on_progress=on_progress)
    try:
        start = time.monotonic()
        content = await fetcher.fetch(url, config.timeout)
        elapsed = int((time.monotonic() - start) * 1000)

        if not content or Extractor.is_too_short(content, config.min_content_length):
            _report_progress(
                index, total, search_result,
                status="short", fetcher=fetcher.__class__.__name__,
                content_length=len(content) if content else 0,
                on_progress=on_progress,
            )
            return None, True

        content = Extractor.truncate(content, config.max_content_length)
        content = Extractor.clean(content)
        _report_progress(
            index, total, search_result,
            status="done", fetcher=fetcher.__class__.__name__,
            content_length=len(content), on_progress=on_progress,
        )
        return ExtractedResult(
            url=url, title=search_result.title, content=content,
            fetcher="trafilatura", fetch_time_ms=elapsed,
        ), False
    except Exception as e:
        _report_progress(
            index, total, search_result,
            status="error", fetcher=fetcher.__class__.__name__,
            error=str(e), on_progress=on_progress,
        )
        return None, True


def _report_progress(
    index: int, total: int, search_result: SearchResult,
    status: str, fetcher: str, content_length: int = 0,
    error: str | None = None, on_progress: ProgressCallback | None = None,
):
    if on_progress is None:
        return
    on_progress(FetchProgress(
        index=index + 1, total=total, url=search_result.url,
        title=search_result.title, status=status, fetcher=fetcher,
        content_length=content_length, error=error,
    ))
