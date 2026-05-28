# 网络搜索总结模块 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现一个免费开源的网络搜索与网页内容提取Python模块，支持动态页面渲染、两阶段并行抓取、进度反馈，可作为库导入也可作为HTTP服务独立部署。

**Architecture:** 搜索引擎与抓取器解耦，通过抽象基类预留扩展点。抓取采用链式 fallback（trafilatura 并行 → Playwright 串行兜底），核心编排函数 `search_and_extract` 协调全流程，通过回调实现进度反馈。

**Tech Stack:** Python 3.10+, duckduckgo-search, trafilatura, playwright, httpx, fastapi, uvicorn, pytest, pytest-asyncio

---

## 文件结构总览

```
uos/
├── LICENSE                           # MIT开源协议
├── README.md                         # 项目说明文档
├── pyproject.toml                    # 项目元数据与依赖
├── docs/
│   └── superpowers/
│       ├── specs/
│       │   └── 2026-05-28-web-search-design.md  # 设计文档(已完成)
│       └── plans/
│           └── 2026-05-28-web-search-plan.md   # 本文件
├── web_search/
│   ├── __init__.py                   # 公开API：search, fetch_url, search_and_extract
│   ├── config.py                     # SearchConfig 数据类
│   ├── models.py                     # SearchResult, ExtractedResult, FetchProgress
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py                   # SearchProvider ABC
│   │   └── duckduckgo.py             # DuckDuckGo 实现
│   ├── fetchers/
│   │   ├── __init__.py
│   │   ├── base.py                   # WebFetcher ABC
│   │   ├── trafilatura_fetcher.py   # 轻量抓取器
│   │   └── playwright_fetcher.py     # 动态页面兜底
│   ├── extractor.py                  # 正文清洗与标准化
│   ├── engine.py                     # 核心编排：search_and_extract 并行策略
│   └── service.py                    # FastAPI HTTP服务 + SSE
└── tests/
    ├── __init__.py
    ├── conftest.py                   # 共享 fixtures
    ├── test_models.py                # 数据模型测试
    ├── test_config.py                # 配置测试
    ├── test_duckduckgo.py            # 搜索引擎测试
    ├── test_trafilatura_fetcher.py   # trafilatura 抓取测试
    ├── test_playwright_fetcher.py    # Playwright 抓取测试
    ├── test_extractor.py             # 正文提取测试
    ├── test_engine.py                # 核心编排集成测试
    └── test_service.py              # HTTP服务测试
```

---

### Task 1: 项目脚手架与基础设施

**Files:**
- Create: `pyproject.toml`
- Create: `LICENSE`
- Create: `README.md`
- Create: `web_search/__init__.py` (占位)
- Create: `web_search/providers/__init__.py`
- Create: `web_search/fetchers/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: 创建 pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.backends._legacy:_Backend"

[project]
name = "web-search"
version = "0.1.0"
description = "网络搜索与网页内容提取模块，支持动态页面渲染与并行抓取"
readme = "README.md"
license = {text = "MIT"}
requires-python = ">=3.10"
dependencies = [
    "duckduckgo-search>=6.0.0",
    "trafilatura>=1.8.0",
    "playwright>=1.40.0",
    "httpx>=0.25.0",
]

[project.optional-dependencies]
service = ["fastapi>=0.110.0", "uvicorn[standard]>=0.29.0"]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-httpx>=0.30.0",
    "httpx>=0.25.0",
    "respx>=0.21.0",
]

[project.scripts]
web-search-server = "web_search.service:main"

[tool.setuptools.packages.find]
include = ["web_search*"]
```

- [ ] **Step 2: 创建 LICENSE (MIT)**

```
MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 3: 创建 README.md**

```markdown
# Web Search

网络搜索与网页内容提取 Python 模块。

## 特性

- 网络搜索（DuckDuckGo，免费无需API Key）
- 智能抓取：静态页面用 trafilatura，动态页面自动降级到 Playwright
- 两阶段并行策略：trafilatura 全并行 + Playwright 串行兜底
- 实时进度反馈（回调 / SSE）
- 双形态：Python库导入 + 独立HTTP服务（FastAPI）

## 快速开始

```bash
pip install -e ".[service]"
playwright install chromium
```

### 作为库使用

```python
from web_search import search_and_extract

results = await search_and_extract("大模型最新进展", on_progress=print)
for r in results:
    print(f"[{r.title}] {r.content[:100]}...")
```

### 作为HTTP服务

```bash
python -m web_search.service --host 0.0.0.0 --port 8900
```

```
POST /api/search          搜索+抓取
GET  /api/search/stream   SSE实时进度
POST /api/fetch           抓取单个URL
GET  /health              健康检查
```

## 扩展

通过实现 `SearchProvider` 和 `WebFetcher` 抽象接口，可接入其他搜索引擎（Bing、SerpAPI、Tavily）和抓取器。

## License

MIT
```

- [ ] **Step 4: 创建所有 `__init__.py` 占位文件**

`web_search/__init__.py`:
```python
```

`web_search/providers/__init__.py`:
```python
```

`web_search/fetchers/__init__.py`:
```python
```

`tests/__init__.py`:
```python
```

- [ ] **Step 5: 创建 tests/conftest.py**

```python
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
```

- [ ] **Step 6: 安装依赖并验证**

Run: `cd /home/ut000520@uos/Desktop/uos && pip install -e ".[dev]" 2>&1 | tail -5`
Expected: "Successfully installed web-search..."

- [ ] **Step 7: 运行空测试验证框架**

Run: `cd /home/ut000520@uos/Desktop/uos && python -m pytest tests/ -v --co`
Expected: "collected 0 items"

---

### Task 2: 数据模型与配置

**Files:**
- Create: `web_search/models.py`
- Create: `web_search/config.py`
- Test: `tests/test_models.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: 编写 models.py 测试**

`tests/test_models.py`:
```python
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
```

- [ ] **Step 2: 编写 config.py 测试**

`tests/test_config.py`:
```python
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
```

- [ ] **Step 3: 实现 models.py**

`web_search/models.py`:
```python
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
```

- [ ] **Step 4: 实现 config.py**

`web_search/config.py`:
```python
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
```

- [ ] **Step 5: 运行测试验证**

Run: `cd /home/ut000520@uos/Desktop/uos && python -m pytest tests/test_models.py tests/test_config.py -v`
Expected: 6 passed

- [ ] **Step 6: 提交**

```bash
git add pyproject.toml LICENSE README.md web_search/__init__.py web_search/providers/__init__.py web_search/fetchers/__init__.py web_search/models.py web_search/config.py tests/
git commit -m "feat: 项目脚手架、数据模型与配置"
```

---

### Task 3: 搜索引擎抽象与 DuckDuckGo 实现

**Files:**
- Create: `web_search/providers/base.py`
- Create: `web_search/providers/duckduckgo.py`
- Test: `tests/test_duckduckgo.py`

- [ ] **Step 1: 实现 SearchProvider 抽象基类**

`web_search/providers/base.py`:
```python
from __future__ import annotations

from abc import ABC, abstractmethod

from web_search.models import SearchResult


class SearchProvider(ABC):

    @abstractmethod
    async def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        """搜索并返回结果列表。"""
```

- [ ] **Step 2: 编写 DuckDuckGo 搜索测试**

`tests/test_duckduckgo.py`:
```python
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from web_search.models import SearchResult
from web_search.providers.duckduckgo import DuckDuckGoProvider


@pytest.mark.asyncio
async def test_search_returns_results():
    mock_response = [
        MagicMock(title="结果一", href="https://example.com/1", body="摘要一"),
        MagicMock(title="结果二", href="https://example.com/2", body="摘要二"),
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
```

- [ ] **Step 3: 实现 DuckDuckGo 搜索**

`web_search/providers/duckduckgo.py`:
```python
from __future__ import annotations

from duckduckgo_search import AsyncDDGS

from web_search.models import SearchResult
from web_search.providers.base import SearchProvider


class DuckDuckGoProvider(SearchProvider):

    async def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        async with AsyncDDGS() as ddgs:
            raw = await ddgs.atext(query, max_results=max_results)
        return [
            SearchResult(
                title=item.get("title", ""),
                url=item.get("href", ""),
                snippet=item.get("body", ""),
            )
            for item in raw
        ]
```

- [ ] **Step 4: 运行测试验证**

Run: `cd /home/ut000520@uos/Desktop/uos && python -m pytest tests/test_duckduckgo.py -v`
Expected: 3 passed

- [ ] **Step 5: 提交**

```bash
git add web_search/providers/ tests/test_duckduckgo.py
git commit -m "feat: SearchProvider 抽象基类与 DuckDuckGo 实现"
```

---

### Task 4: 抓取器抽象与 trafilatura 实现

**Files:**
- Create: `web_search/fetchers/base.py`
- Create: `web_search/fetchers/trafilatura_fetcher.py`
- Test: `tests/test_trafilatura_fetcher.py`

- [ ] **Step 1: 实现 WebFetcher 抽象基类**

`web_search/fetchers/base.py`:
```python
from __future__ import annotations

from abc import ABC, abstractmethod


class WebFetcher(ABC):

    @abstractmethod
    async def fetch(self, url: str, timeout: int = 15) -> str:
        """抓取URL并返回正文文本。"""

    @abstractmethod
    def can_handle(self, url: str) -> bool:
        """判断是否能处理该URL。"""
```

- [ ] **Step 2: 编写 trafilatura 抓取测试**

`tests/test_trafilatura_fetcher.py`:
```python
import pytest
from unittest.mock import patch, AsyncMock

from web_search.fetchers.trafilatura_fetcher import TrafilaturaFetcher


@pytest.mark.asyncio
async def test_fetch_returns_content():
    with patch("web_search.fetchers.trafilatura_fetcher.trafilatura") as mock_tf:
        mock_tf.fetch_url.return_value = "这是提取到的正文内容。"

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
```

- [ ] **Step 3: 实现 trafilatura 抓取器**

`web_search/fetchers/trafilatura_fetcher.py`:
```python
from __future__ import annotations

from urllib.parse import urlparse

import trafilatura

from web_search.config import SearchConfig
from web_search.fetchers.base import WebFetcher


class TrafilaturaFetcher(WebFetcher):

    def __init__(self, config: SearchConfig | None = None):
        self._config = config or SearchConfig()

    async def fetch(self, url: str, timeout: int = 15) -> str:
        downloaded = trafilatura.fetch_url(
            url, timeout=timeout, user_agent=self._config.user_agent
        )
        if downloaded is None:
            return ""
        result = trafilatura.extract(downloaded, include_tables=False, include_images=False)
        return result or ""

    def can_handle(self, url: str) -> bool:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https")
```

- [ ] **Step 4: 运行测试验证**

Run: `cd /home/ut000520@uos/Desktop/uos && python -m pytest tests/test_trafilatura_fetcher.py -v`
Expected: 3 passed

- [ ] **Step 5: 提交**

```bash
git add web_search/fetchers/ tests/test_trafilatura_fetcher.py
git commit -m "feat: WebFetcher 抽象基类与 trafilatura 实现"
```

---

### Task 5: Playwright 兜底抓取器

**Files:**
- Create: `web_search/fetchers/playwright_fetcher.py`
- Test: `tests/test_playwright_fetcher.py`

- [ ] **Step 1: 编写 Playwright 抓取测试**

`tests/test_playwright_fetcher.py`:
```python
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

    mock_browser = MagicMock()
    mock_browser.new_page = MagicMock(return_value=mock_page)
    mock_browser.close = MagicMock()

    with patch("web_search.fetchers.playwright_fetcher.async_playwright") as mock_pw:
        mock_pw.return_value.__aenter__ = AsyncMock()
        mock_pw.return_value.__aenter__.return_value.chromium.launch = AsyncMock(
            return_value=mock_browser
        )
        mock_pw.return_value.__aexit__ = AsyncMock(return_value=False)

        fetcher = PlaywrightFetcher(headless=True)
        result = await fetcher.fetch("https://example.com")

    assert "页面正文内容" in result


@pytest.mark.asyncio
async def test_fetch_returns_empty_on_error():
    with patch("web_search.fetchers.playwright_fetcher.async_playwright") as mock_pw:
        mock_pw.return_value.__aenter__ = AsyncMock(side_effect=RuntimeError("浏览器未安装"))
        mock_pw.return_value.__aexit__ = AsyncMock(return_value=False)

        fetcher = PlaywrightFetcher(headless=True)
        result = await fetcher.fetch("https://example.com")

    assert result == ""


def test_can_handle_all_http():
    fetcher = PlaywrightFetcher(headless=True)
    assert fetcher.can_handle("https://example.com") is True
    assert fetcher.can_handle("ftp://example.com") is False
```

- [ ] **Step 2: 实现 Playwright 抓取器**

`web_search/fetchers/playwright_fetcher.py`:
```python
from __future__ import annotations

from urllib.parse import urlparse

from playwright.async_api import async_playwright

from web_search.config import SearchConfig
from web_search.fetchers.base import WebFetcher

_JS_EXTRACT_BODY = """
() => {
    const scripts = document.querySelectorAll('script, style, nav, footer, header');
    scripts.forEach(s => s.remove());
    return document.body.innerText || document.body.textContent || '';
}
"""


class PlaywrightFetcher(WebFetcher):

    def __init__(self, headless: bool = True, config: SearchConfig | None = None):
        self._headless = headless
        self._config = config or SearchConfig()

    async def fetch(self, url: str, timeout: int = 15) -> str:
        try:
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(headless=self._headless)
                page = await browser.new_page()
                try:
                    await page.goto(url, timeout=timeout * 1000, wait_until="domcontentloaded")
                    await page.wait_for_load_state("networkidle", timeout=timeout * 1000)
                    content = await page.evaluate(_JS_EXTRACT_BODY)
                    return content.strip()
                finally:
                    await page.close()
                    await browser.close()
        except Exception:
            return ""

    def can_handle(self, url: str) -> bool:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https")
```

- [ ] **Step 3: 运行测试验证**

Run: `cd /home/ut000520@uos/Desktop/uos && python -m pytest tests/test_playwright_fetcher.py -v`
Expected: 3 passed

- [ ] **Step 4: 提交**

```bash
git add web_search/fetchers/playwright_fetcher.py tests/test_playwright_fetcher.py
git commit -m "feat: Playwright 动态页面兜底抓取器"
```

---

### Task 6: 正文提取器

**Files:**
- Create: `web_search/extractor.py`
- Test: `tests/test_extractor.py`

- [ ] **Step 1: 编写提取器测试**

`tests/test_extractor.py`:
```python
from web_search.extractor import Extractor


def test_clean_removes_excess_whitespace():
    text = "这是   一段  \n\n   包含\n多余空白的内容。"
    result = Extractor.clean(text)
    assert "  " not in result
    assert "\n\n" not in result


def test_truncate_limits_length():
    text = "字" * 300
    result = Extractor.truncate(text, max_length=100)
    assert len(result) <= 100


def test_is_too_short():
    assert Extractor.is_too_short("", min_length=200) is True
    assert Extractor.is_too_short("短", min_length=200) is True
    assert Extractor.is_too_short("a" * 200, min_length=200) is False


def test_clean_preserves_chinese_content():
    text = "这是中文内容，包含标点符号，以及数字123和英文English。"
    result = Extractor.clean(text)
    assert "中文内容" in result
    assert "English" in result
```

- [ ] **Step 2: 实现提取器**

`web_search/extractor.py`:
```python
from __future__ import annotations

import re


class Extractor:

    @staticmethod
    def clean(text: str) -> str:
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        text = re.sub(r"^\s+|\s+$", "", text, flags=re.MULTILINE)
        return text.strip()

    @staticmethod
    def truncate(text: str, max_length: int = 20000) -> str:
        if len(text) <= max_length:
            return text
        return text[:max_length] + "..."

    @staticmethod
    def is_too_short(text: str, min_length: int = 200) -> bool:
        return len(text.strip()) < min_length
```

- [ ] **Step 3: 运行测试验证**

Run: `cd /home/ut000520@uos/Desktop/uos && python -m pytest tests/test_extractor.py -v`
Expected: 4 passed

- [ ] **Step 4: 提交**

```bash
git add web_search/extractor.py tests/test_extractor.py
git commit -m "feat: 正文提取器（清洗、截断、短文本检测）"
```

---

### Task 7: 核心编排引擎（并行策略 + 进度反馈）

**Files:**
- Create: `web_search/engine.py`
- Test: `tests/test_engine.py`

这是最核心的文件，实现 `search_and_extract` 的两阶段并行策略。

- [ ] **Step 1: 编写引擎测试**

`tests/test_engine.py`:
```python
import pytest
from unittest.mock import AsyncMock, MagicMock
from web_search.config import SearchConfig
from web_search.engine import search_and_extract, _fetch_single
from web_search.models import SearchResult, FetchProgress


def _make_result(url: str, title: str = "标题"):
    return SearchResult(title=title, url=url, snippet="摘要")


@pytest.mark.asyncio
async def test_fetch_single_success(monkeypatch):
    mock_fetcher = AsyncMock()
    mock_fetcher.fetch = AsyncMock(return_value="足够长的正文内容，超过200字。" * 5)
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

    from web_search.engine import SearchAndExtractEngine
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
```

- [ ] **Step 2: 实现核心引擎**

`web_search/engine.py`:
```python
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field

from web_search.config import SearchConfig
from web_search.extractor import Extractor
from web_search.fetchers.base import WebFetcher
from web_search.models import (
    ExtractedResult,
    FetchProgress,
    ProgressCallback,
    SearchResult,
)
from web_search.providers.base import SearchProvider

logger = logging.getLogger(__name__)


class SearchAndExtractEngine:

    def __init__(
        self,
        provider: SearchProvider,
        primary_fetcher: WebFetcher,
        fallback_fetcher: WebFetcher | None = None,
        config: SearchConfig | None = None,
    ):
        self._provider = provider
        self._primary = primary_fetcher
        self._fallback = fallback_fetcher
        self._config = config or SearchConfig()

    async def run(
        self,
        query: str,
        on_progress: ProgressCallback | None = None,
    ) -> list[ExtractedResult]:
        # 1. 搜索
        search_results = await self._provider.search(query, self._config.max_results)
        if not search_results:
            return []

        # 2. trafilatura 并行抓取
        tasks = [
            _fetch_single(
                index=i, total=len(search_results),
                search_result=r,
                fetcher=self._primary,
                config=self._config,
                on_progress=on_progress,
            )
            for i, r in enumerate(search_results)
        ]
        phase1_results = await asyncio.gather(*tasks, return_exceptions=True)

        # 分离成功结果与需要兜底的
        extracted: list[ExtractedResult | None] = []
        fallback_items: list[tuple[int, SearchResult]] = []

        for i, item in enumerate(phase1_results):
            if isinstance(item, Exception):
                fallback_items.append((i, search_results[i]))
            elif item is None:
                fallback_items.append((i, search_results[i]))
            else:
                result, _ = item
                extracted.append(result)

        # 3. Playwright 串行兜底
        if fallback_items and self._fallback:
            for index, sr in fallback_items:
                _report_progress(
                    index, len(search_results), sr,
                    status="fallback", fetcher=self._fallback.__class__.__name__,
                    on_progress=on_progress,
                )
                try:
                    start = time.monotonic()
                    content = await self._fallback.fetch(sr.url, self._config.timeout)
                    elapsed = int((time.monotonic() - start) * 1000)
                    if content and not Extractor.is_too_short(content, self._config.min_content_length):
                        content = Extractor.truncate(content, self._config.max_content_length)
                        content = Extractor.clean(content)
                        _report_progress(
                            index, len(search_results), sr,
                            status="done", fetcher=self._fallback.__class__.__name__,
                            content_length=len(content), on_progress=on_progress,
                        )
                        extracted.append(ExtractedResult(
                            url=sr.url, title=sr.title, content=content,
                            fetcher="playwright", fetch_time_ms=elapsed,
                        ))
                    else:
                        _report_progress(
                            index, len(search_results), sr,
                            status="error", fetcher=self._fallback.__class__.__name__,
                            error="fallback content too short",
                            on_progress=on_progress,
                        )
                except Exception as e:
                    _report_progress(
                        index, len(search_results), sr,
                        status="error", fetcher=self._fallback.__class__.__name__,
                        error=str(e), on_progress=on_progress,
                    )

        return extracted


async def _fetch_single(
    index: int,
    total: int,
    search_result: SearchResult,
    fetcher: WebFetcher,
    config: SearchConfig,
    on_progress: ProgressCallback | None = None,
) -> tuple[ExtractedResult | None, bool]:
    """抓取单个URL。返回 (result, need_fallback)。"""
    url = search_result.url
    _report_progress(index, total, search_result, status="fetching",
                    fetcher=fetcher.__class__.__name__, on_progress=on_progress)
    try:
        start = time.monotonic()
        content = await fetcher.fetch(url, config.timeout)
        elapsed = int((time.monotonic() - start) * 1000)

        if not content or Extractor.is_too_short(content, config.min_content_length):
            _report_progress(
                index, total, search_result,
                status="short", fetcher=fetcher.__class__.__name__,
                content_length=len(content), on_progress=on_progress,
            )
            return None, True

        content = Extractor.truncate(content, config.max_content_length)
        content = Extractor.clean(content)
        _report_progress(
            index, total, search_result,
            status="done", fetcher=fetcher.__class__.__name__,
            content_length=len(content), on_progress=on_progress,
        )
        return ExtractedResult(
            url=url, title=search_result.title, content=content,
            fetcher="trafilatura", fetch_time_ms=elapsed,
        ), False
    except Exception as e:
        _report_progress(
            index, total, search_result,
            status="error", fetcher=fetcher.__class__.__name__,
            error=str(e), on_progress=on_progress,
        )
        return None, True


def _report_progress(
    index: int, total: int, search_result: SearchResult,
    status: str, fetcher: str, content_length: int = 0,
    error: str | None = None, on_progress: ProgressCallback | None = None,
):
    if on_progress is None:
        return
    on_progress(FetchProgress(
        index=index + 1, total=total, url=search_result.url,
        title=search_result.title, status=status, fetcher=fetcher,
        content_length=content_length, error=error,
    ))
```

- [ ] **Step 3: 运行测试验证**

Run: `cd /home/ut000520@uos/Desktop/uos && python -m pytest tests/test_engine.py -v`
Expected: 4 passed

- [ ] **Step 4: 提交**

```bash
git add web_search/engine.py tests/test_engine.py
git commit -m "feat: 核心编排引擎（两阶段并行 + 进度反馈）"
```

---

### Task 8: 公开 API 封装

**Files:**
- Modify: `web_search/__init__.py`

- [ ] **Step 1: 实现公开API**

`web_search/__init__.py`:
```python
from __future__ import annotations

import asyncio
from typing import Callable

from web_search.config import SearchConfig
from web_search.engine import SearchAndExtractEngine
from web_search.fetchers.playwright_fetcher import PlaywrightFetcher
from web_search.fetchers.trafilatura_fetcher import TrafilaturaFetcher
from web_search.models import (
    ExtractedResult,
    FetchProgress,
    ProgressCallback,
    SearchResult,
)
from web_search.providers.duckduckgo import DuckDuckGoProvider
from web_search.providers.base import SearchProvider
from web_search.fetchers.base import WebFetcher

__all__ = [
    "search_and_extract",
    "search_and_extract_sync",
    "search",
    "search_sync",
    "fetch_url",
    "fetch_url_sync",
    "SearchConfig",
    "SearchResult",
    "ExtractedResult",
    "FetchProgress",
    "ProgressCallback",
    "SearchProvider",
    "WebFetcher",
    "create_engine",
]


def create_engine(
    config: SearchConfig | None = None,
) -> SearchAndExtractEngine:
    config = config or SearchConfig()
    return SearchAndExtractEngine(
        provider=DuckDuckGoProvider(),
        primary_fetcher=TrafilaturaFetcher(config),
        fallback_fetcher=PlaywrightFetcher(headless=config.headless, config=config),
        config=config,
    )


async def search_and_extract(
    query: str,
    on_progress: ProgressCallback | None = None,
    config: SearchConfig | None = None,
) -> list[ExtractedResult]:
    engine = create_engine(config)
    return await engine.run(query, on_progress=on_progress)


def search_and_extract_sync(
    query: str,
    on_progress: ProgressCallback | None = None,
    config: SearchConfig | None = None,
) -> list[ExtractedResult]:
    return asyncio.run(search_and_extract(query, on_progress=on_progress, config=config))


async def search(
    query: str,
    max_results: int = 10,
    config: SearchConfig | None = None,
) -> list[SearchResult]:
    config = config or SearchConfig()
    provider = DuckDuckGoProvider()
    return await provider.search(query, max_results=max_results)


def search_sync(
    query: str,
    max_results: int = 10,
    config: SearchConfig | None = None,
) -> list[SearchResult]:
    return asyncio.run(search(query, max_results=max_results, config=config))


async def fetch_url(
    url: str,
    timeout: int = 15,
    config: SearchConfig | None = None,
) -> str:
    from web_search.extractor import Extractor
    config = config or SearchConfig()
    fetcher = TrafilaturaFetcher(config)
    content = await fetcher.fetch(url, timeout)
    if not content or Extractor.is_too_short(content, config.min_content_length):
        pw = PlaywrightFetcher(headless=config.headless, config=config)
        content = await pw.fetch(url, timeout)
    if content:
        content = Extractor.truncate(content, config.max_content_length)
        content = Extractor.clean(content)
    return content


def fetch_url_sync(
    url: str,
    timeout: int = 15,
    config: SearchConfig | None = None,
) -> str:
    return asyncio.run(fetch_url(url, timeout=timeout, config=config))
```

- [ ] **Step 2: 运行全量测试**

Run: `cd /home/ut000520@uos/Desktop/uos && python -m pytest tests/ -v`
Expected: all passed

- [ ] **Step 3: 提交**

```bash
git add web_search/__init__.py
git commit -m "feat: 公开API封装（async/sync 双模式）"
```

---

### Task 9: HTTP 服务层（FastAPI + SSE）

**Files:**
- Create: `web_search/service.py`
- Test: `tests/test_service.py`

- [ ] **Step 1: 编写服务层测试**

`tests/test_service.py`:
```python
import pytest
from httpx import AsyncClient, ASGITransport

from web_search.service import create_app
from unittest.mock import AsyncMock, patch, MagicMock


@pytest.fixture
def mock_engine():
    engine = AsyncMock()
    engine.run = AsyncMock(return_value=[
        MagicMock(url="https://a.com", title="文章A", content="正文A", fetcher="trafilatura"),
    ])
    return engine


@pytest.fixture
def app(mock_engine, monkeypatch):
    from web_search import create_engine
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
    from web_search import fetch_url
    monkeypatch.setattr("web_search.service.fetch_url", AsyncMock(return_value="内容"))
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/fetch", json={"url": "https://example.com"})
    assert resp.status_code == 200
    assert resp.json()["content"] == "内容"
```

- [ ] **Step 2: 实现 HTTP 服务**

`web_search/service.py`:
```python
from __future__ import annotations

import argparse
import asyncio
import json
import logging

import uvicorn
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from web_search import create_engine, fetch_url
from web_search.models import ExtractedResult, FetchProgress

logger = logging.getLogger(__name__)


class SearchRequest(BaseModel):
    query: str
    max_results: int = 10


class FetchRequest(BaseModel):
    url: str
    timeout: int = 15


class FetchResponse(BaseModel):
    url: str
    content: str


def create_app() -> FastAPI:
    app = FastAPI(title="Web Search API", version="0.1.0")

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.post("/api/search")
    async def search(req: SearchRequest):
        engine = create_engine()
        results = await engine.run(req.query)
        return {
            "results": [
                {
                    "url": r.url,
                    "title": r.title,
                    "content": r.content,
                    "fetcher": r.fetcher,
                    "fetch_time_ms": r.fetch_time_ms,
                }
                for r in results
            ]
        }

    @app.get("/api/search/stream")
    async def search_stream(query: str, max_results: int = 10):
        async def event_generator():
            progress_queue: asyncio.Queue[dict | None] = asyncio.Queue()
            engine = create_engine()
            run_task = asyncio.create_task(
                _run_with_sse(engine, query, progress_queue)
            )
            while True:
                event = await progress_queue.get()
                if event is None:
                    break
                yield f"event: progress\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"
            await run_task
        return StreamingResponse(event_generator(), media_type="text/event-stream")

    @app.post("/api/fetch")
    async def fetch(req: FetchRequest):
        content = await fetch_url(req.url, req.timeout)
        return FetchResponse(url=req.url, content=content)

    return app


async def _run_with_sse(engine, query: str, queue: asyncio.Queue):
    def on_progress(p: FetchProgress):
        queue.put_nowait({
            "index": p.index,
            "total": p.total,
            "url": p.url,
            "title": p.title,
            "status": p.status,
            "fetcher": p.fetcher,
            "content_length": p.content_length,
            "error": p.error,
        })

    results = await engine.run(query, on_progress=on_progress)
    for r in results:
        await queue.put({
            "url": r.url, "title": r.title, "content": r.content,
            "fetcher": r.fetcher, "fetch_time_ms": r.fetch_time_ms,
        })
    await queue.put(None)


def main():
    parser = argparse.ArgumentParser(description="Web Search HTTP Service")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8900)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    uvicorn.run("web_search.service:create_app", host=args.host, port=args.port, factory=True)


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: 运行测试验证**

Run: `cd /home/ut000520@uos/Desktop/uos && pip install -e ".[service]" -q && python -m pytest tests/test_service.py -v`
Expected: 3 passed

- [ ] **Step 4: 提交**

```bash
git add web_search/service.py tests/test_service.py
git commit -m "feat: FastAPI HTTP服务层（REST + SSE）"
```

---

### Task 10: 集成验证与真实搜索测试

**Files:**
- Modify: 无（仅运行验证）

- [ ] **Step 1: 安装 Playwright 浏览器**

Run: `cd /home/ut000520@uos/Desktop/uos && python -m playwright install chromium 2>&1 | tail -3`
Expected: "Chromium downloaded to..."

- [ ] **Step 2: 运行全量单元测试**

Run: `cd /home/ut000520@uos/Desktop/uos && python -m pytest tests/ -v`
Expected: all passed

- [ ] **Step 3: 真实搜索集成测试脚本（手动验证）**

```bash
cd /home/ut000520@uos/Desktop/uos && python -c "
import asyncio
from web_search import search_and_extract

async def main():
    results = await search_and_extract('Python asyncio 教程', on_progress=lambda p: print(p))
    for r in results:
        print(f'--- {r.title} [{r.fetcher}] {r.fetch_time_ms}ms ---')
        print(r.content[:200])
        print()

asyncio.run(main())
"
```

Expected: 能搜索到结果并打印网页正文内容

- [ ] **Step 4: 最终提交**

```bash
git add -A
git commit -m "feat: 完成网络搜索总结模块 v0.1.0"
```

---

## 实现顺序总结

| Task | 内容 | 依赖 |
|------|------|------|
| 1 | 项目脚手架（LICENSE、README、pyproject.toml） | 无 |
| 2 | 数据模型 + 配置 | Task 1 |
| 3 | SearchProvider + DuckDuckGo | Task 2 |
| 4 | WebFetcher + trafilatura | Task 2 |
| 5 | Playwright 兜底抓取器 | Task 2 |
| 6 | 正文提取器 | Task 2 |
| 7 | 核心编排引擎 | Task 2, 3, 4, 5, 6 |
| 8 | 公开 API 封装 | Task 7 |
| 9 | HTTP 服务层 | Task 7, 8 |
| 10 | 集成验证 | 全部 |
