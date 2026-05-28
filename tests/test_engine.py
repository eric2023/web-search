import pytest
from unittest.mock import AsyncMock, MagicMock
from web_search.config import SearchConfig
from web_search.engine import SearchAndExtractEngine, _fetch_single
from web_search.models import SearchResult, FetchProgress


def _make_result(url: str, title: str = "标题"):
    return SearchResult(title=title, url=url, snippet="摘要")


@pytest.mark.asyncio
async def test_fetch_single_success():
    mock_fetcher = AsyncMock()
    mock_fetcher.fetch = AsyncMock(return_value="足够长的正文内容，超过200字。" * 20)
    mock_fetcher.can_handle = MagicMock(return_value=True)

    progress_calls = []
    def on_progress(p):
        progress_calls.append(p)

    result, need_fallback = await _fetch_single(
        index=0, total=2, search_result=_make_result("https://a.com"),
        fetcher=mock_fetcher, config=SearchConfig(), on_progress=on_progress
    )
    assert result is not None
    assert result.url == "https://a.com"
    assert need_fallback is False


@pytest.mark.asyncio
async def test_fetch_single_short_triggers_fallback():
    mock_fetcher = AsyncMock()
    mock_fetcher.fetch = AsyncMock(return_value="短")
    mock_fetcher.can_handle = MagicMock(return_value=True)

    result, need_fallback = await _fetch_single(
        index=0, total=1, search_result=_make_result("https://a.com"),
        fetcher=mock_fetcher, config=SearchConfig(), on_progress=None
    )
    assert result is None
    assert need_fallback is True


@pytest.mark.asyncio
async def test_fetch_single_error():
    mock_fetcher = AsyncMock()
    mock_fetcher.fetch = AsyncMock(side_effect=Exception("连接失败"))
    mock_fetcher.can_handle = MagicMock(return_value=True)

    progress_calls = []
    def on_progress(p):
        progress_calls.append(p)

    result, need_fallback = await _fetch_single(
        index=0, total=1, search_result=_make_result("https://a.com"),
        fetcher=mock_fetcher, config=SearchConfig(), on_progress=on_progress
    )
    assert result is None
    assert need_fallback is True
    assert progress_calls[-1].status == "error"


@pytest.mark.asyncio
async def test_search_and_extract_full_flow():
    mock_provider = AsyncMock()
    mock_provider.search = AsyncMock(return_value=[
        _make_result("https://a.com", "文章A"),
        _make_result("https://b.com", "文章B"),
    ])

    mock_trafilatura = AsyncMock()
    mock_trafilatura.fetch = AsyncMock(return_value="A正文" * 100)
    mock_trafilatura.can_handle = MagicMock(return_value=True)

    mock_playwright = AsyncMock()
    mock_playwright.fetch = AsyncMock(return_value="B兜底正文" * 100)
    mock_playwright.can_handle = MagicMock(return_value=True)

    progress_calls = []
    def on_progress(p):
        progress_calls.append(p)

    engine = SearchAndExtractEngine(
        provider=mock_provider,
        primary_fetcher=mock_trafilatura,
        fallback_fetcher=mock_playwright,
        config=SearchConfig(),
    )
    results = await engine.run("测试查询", on_progress=on_progress)

    assert len(results) == 2
    assert results[0].url == "https://a.com"
    assert results[1].url == "https://b.com"
    assert len(progress_calls) >= 2
