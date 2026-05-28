import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, patch, MagicMock

from web_search.service import create_app


@pytest.fixture
def mock_engine():
    engine = AsyncMock()
    mock_result = MagicMock(
        url="https://a.com",
        title="文章A",
        content="正文A",
        fetcher="trafilatura",
        fetch_time_ms=500,
    )
    engine.run = AsyncMock(return_value=[mock_result])
    return engine


@pytest.fixture
def app(mock_engine, monkeypatch):
    monkeypatch.setattr("web_search.service.create_engine", lambda *a, **k: mock_engine)
    return create_app()


@pytest.mark.asyncio
async def test_health_check(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_search_endpoint(app, mock_engine):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/search", json={"query": "测试"})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["results"]) == 1
    assert data["results"][0]["title"] == "文章A"


@pytest.mark.asyncio
async def test_fetch_endpoint(monkeypatch):
    monkeypatch.setattr("web_search.service.fetch_url", AsyncMock(return_value="内容"))
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/fetch", json={"url": "https://example.com"})
    assert resp.status_code == 200
    assert resp.json()["content"] == "内容"
