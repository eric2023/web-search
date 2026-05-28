import pytest
from unittest.mock import patch, AsyncMock

from web_search.fetchers.trafilatura_fetcher import TrafilaturaFetcher


@pytest.mark.asyncio
async def test_fetch_returns_content():
    with patch("web_search.fetchers.trafilatura_fetcher.trafilatura") as mock_tf:
        mock_tf.fetch_url.return_value = "<html><body>这是提取到的正文内容。</body></html>"
        mock_tf.extract.return_value = "这是提取到的正文内容。"

        fetcher = TrafilaturaFetcher()
        result = await fetcher.fetch("https://example.com/article")

    assert result == "这是提取到的正文内容。"


@pytest.mark.asyncio
async def test_fetch_returns_empty_on_failure():
    with patch("web_search.fetchers.trafilatura_fetcher.trafilatura") as mock_tf:
        mock_tf.fetch_url.return_value = None

        fetcher = TrafilaturaFetcher()
        result = await fetcher.fetch("https://invalid-url")

    assert result == ""


def test_can_handle_all():
    fetcher = TrafilaturaFetcher()
    assert fetcher.can_handle("https://example.com") is True
    assert fetcher.can_handle("http://example.com") is True
    assert fetcher.can_handle("ftp://example.com") is False
