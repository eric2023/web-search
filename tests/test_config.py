from web_search.config import SearchConfig


def test_default_config():
    c = SearchConfig()
    assert c.max_results == 10
    assert c.timeout == 15
    assert c.min_content_length == 200
    assert c.max_content_length == 20000
    assert c.retry_count == 2
    assert c.headless is True
    assert c.parallel_fallback is False


def test_custom_config():
    c = SearchConfig(max_results=5, timeout=30, min_content_length=100)
    assert c.max_results == 5
    assert c.timeout == 30
    assert c.min_content_length == 100
