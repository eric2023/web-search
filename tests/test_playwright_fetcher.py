import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from web_search.fetchers.playwright_fetcher import PlaywrightFetcher


@pytest.mark.asyncio
async def test_fetch_extracts_body_text():
    mock_page = AsyncMock()
    mock_page.goto = AsyncMock()
    mock_page.wait_for_load_state = AsyncMock()
    mock_page.evaluate = AsyncMock(return_value="页面正文内容，足够长可以正常提取。")
    mock_page.close = AsyncMock()

    mock_browser = AsyncMock()
    mock_browser.new_page = AsyncMock(return_value=mock_page)
    mock_browser.close = AsyncMock()

    mock_pw_instance = MagicMock()
    mock_pw_instance.chromium = MagicMock()
    mock_pw_instance.chromium.launch = AsyncMock(return_value=mock_browser)
    mock_pw_instance.__aenter__ = AsyncMock(return_value=mock_pw_instance)
    mock_pw_instance.__aexit__ = AsyncMock(return_value=False)

    with patch("web_search.fetchers.playwright_fetcher.async_playwright") as mock_ap:
        mock_ap.return_value = mock_pw_instance

        fetcher = PlaywrightFetcher(headless=True)
        result = await fetcher.fetch("https://example.com")

    assert "页面正文内容" in result


@pytest.mark.asyncio
async def test_fetch_returns_empty_on_error():
    mock_pw_instance = MagicMock()
    mock_pw_instance.__aenter__ = AsyncMock(side_effect=RuntimeError("浏览器未安装"))
    mock_pw_instance.__aexit__ = AsyncMock(return_value=False)

    with patch("web_search.fetchers.playwright_fetcher.async_playwright") as mock_ap:
        mock_ap.return_value = mock_pw_instance

        fetcher = PlaywrightFetcher(headless=True)
        result = await fetcher.fetch("https://example.com")

    assert result == ""


def test_can_handle_all_http():
    fetcher = PlaywrightFetcher(headless=True)
    assert fetcher.can_handle("https://example.com") is True
    assert fetcher.can_handle("ftp://example.com") is False
