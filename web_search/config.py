from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SearchConfig:
    max_results: int = 10
    timeout: int = 15
    min_content_length: int = 200
    max_content_length: int = 20000
    user_agent: str = field(default_factory=lambda: (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    ))
    retry_count: int = 2
    headless: bool = True
    parallel_fallback: bool = False
