from web_search.models import SearchResult, ExtractedResult, FetchProgress


def test_search_result_creation():
    r = SearchResult(title="标题", url="https://example.com", snippet="摘要")
    assert r.title == "标题"
    assert r.url == "https://example.com"
    assert r.snippet == "摘要"


def test_extracted_result_creation():
    r = ExtractedResult(
        url="https://example.com", title="标题", content="正文内容",
        fetcher="trafilatura", fetch_time_ms=500
    )
    assert r.fetcher == "trafilatura"
    assert r.fetch_time_ms == 500


def test_fetch_progress_creation():
    p = FetchProgress(
        index=1, total=10, url="https://example.com", title="标题",
        status="done", fetcher="trafilatura", content_length=1000, error=None
    )
    assert p.status == "done"
    assert p.error is None


def test_fetch_progress_with_error():
    p = FetchProgress(
        index=1, total=10, url="https://example.com", title="标题",
        status="error", fetcher="trafilatura", content_length=0, error="timeout"
    )
    assert p.error == "timeout"
