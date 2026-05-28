from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


@dataclass(frozen=True)
class SearchResult:
    title: str
    url: str
    snippet: str


@dataclass
class ExtractedResult:
    url: str
    title: str
    content: str
    fetcher: str
    fetch_time_ms: int


@dataclass
class FetchProgress:
    index: int
    total: int
    url: str
    title: str
    status: str
    fetcher: str
    content_length: int = 0
    error: str | None = None


ProgressCallback = Callable[[FetchProgress], None]
