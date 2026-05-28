import pytest
from unittest.mock import AsyncMock, patch

from web_search.models import SearchResult
from web_search.providers.duckduckgo import DuckDuckGoProvider


@pytest.mark.asyncio
async def test_search_returns_results():
    mock_response = [
        {"title": "结果一", "href": "https://example.com/1", "body": "摘要一"},
        {"title": "结果二", "href": "https://example.com/2", "body": "摘要二"},
    ]
    with patch("web_search.providers.duckduckgo.AsyncDDGS") as mock_ddgs:
        mock_client = AsyncMock()
        mock_client.atext.return_value = mock_response
        mock_ddgs.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_ddgs.return_value.__aexit__ = AsyncMock(return_value=False)

        provider = DuckDuckGoProvider()
        results = await provider.search("测试查询", max_results=2)

    assert len(results) == 2
    assert results[0].title == "结果一"
    assert results[0].url == "https://example.com/1"
    assert results[0].snippet == "摘要一"


@pytest.mark.asyncio
async def test_search_handles_empty_results():
    with patch("web_search.providers.duckduckgo.AsyncDDGS") as mock_ddgs:
        mock_client = AsyncMock()
        mock_client.atext.return_value = []
        mock_ddgs.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_ddgs.return_value.__aexit__ = AsyncMock(return_value=False)

        provider = DuckDuckGoProvider()
        results = await provider.search("不存在的查询")

    assert results == []


@pytest.mark.asyncio
async def test_search_handles_exception():
    with patch("web_search.providers.duckduckgo.AsyncDDGS") as mock_ddgs:
        mock_client = AsyncMock()
        mock_client.atext.side_effect = Exception("网络错误")
        mock_ddgs.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_ddgs.return_value.__aexit__ = AsyncMock(return_value=False)

        provider = DuckDuckGoProvider()
        with pytest.raises(Exception, match="网络错误"):
            await provider.search("测试")
