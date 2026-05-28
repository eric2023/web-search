import pytest


@pytest.fixture
def sample_search_results():
    from web_search.models import SearchResult
    return [
        SearchResult(title="文章一", url="https://example.com/1", snippet="摘要1"),
        SearchResult(title="文章二", url="https://example.com/2", snippet="摘要2"),
    ]


@pytest.fixture
def sample_config():
    from web_search.config import SearchConfig
    return SearchConfig()
