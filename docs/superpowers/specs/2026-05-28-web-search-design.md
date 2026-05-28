# 网络搜索总结模块设计方案

**日期**: 2026-05-28
**状态**: 已批准

## 1. 目标

为现有智能体框架新增网络搜索与网页内容提取能力。模块负责**搜索+抓取+内容提取**，不做总结（由框架LLM层处理）。

## 2. 约束

- **部署环境**: 本地桌面，资源充足
- **形态**: 既能作为Python库导入，也能作为独立HTTP服务部署
- **语言**: 中文优先
- **成本**: 优先免费开源
- **LLM**: 框架已有LLM能力，模块不内置LLM调用
- **Python**: >= 3.10

## 3. 技术选型

| 依赖 | 用途 | 类型 |
|------|------|------|
| `duckduckgo-search` | 搜索引擎 | 必须（默认） |
| `trafilatura` | 轻量网页抓取+正文提取 | 必须（默认） |
| `playwright` | 动态页面兜底抓取 | 必须（默认） |
| `fastapi` + `uvicorn` | HTTP服务 | 可选 |
| `httpx` | 异步HTTP客户端 | 必须 |
| `beautifulsoup4` | HTML辅助解析 | 可选 |

## 4. 项目结构

```
web_search/
├── __init__.py                # 公开API
├── providers/
│   ├── __init__.py
│   ├── base.py                # SearchProvider 抽象基类
│   └── duckduckgo.py          # DuckDuckGo 搜索实现
├── fetchers/
│   ├── __init__.py
│   ├── base.py                # WebFetcher 抽象基类
│   ├── trafilatura_fetcher.py # 轻量抓取（默认）
│   └── playwright_fetcher.py  # 动态页面兜底
├── extractor.py               # 正文提取与清洗
├── service.py                 # HTTP服务层（FastAPI）
└── config.py                  # 配置管理
```

## 5. 架构与流程

### 核心流程

```
search_and_extract(query, on_progress?)
  → SearchProvider.search()           # 搜索阶段（串行，快）
  → trafilatura 并行抓取全部结果       # 第1阶段（并行，asyncio.gather）
  → 筛选失败/内容过短的结果
  → Playwright 串行兜底               # 第2阶段（串行，并发限制=1）
  → Extractor.extract() 清洗正文
  → 返回 list[ExtractedResult]
```

### 两阶段并行策略

- **第1阶段**: trafilatura 全并行（纯网络请求，10条约2-3秒）
- **第2阶段**: Playwright 串行兜底（浏览器实例，并发限制=1）
- 内容过短阈值（<200字）自动触发兜底

## 6. 数据模型

```python
@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str

@dataclass
class ExtractedResult:
    url: str
    title: str
    content: str
    fetcher: str              # "trafilatura" | "playwright"
    fetch_time_ms: int

@dataclass
class FetchProgress:
    index: int
    total: int
    url: str
    title: str
    status: str               # "fetching" | "done" | "short" | "error" | "fallback"
    fetcher: str
    content_length: int
    error: str | None

ProgressCallback = Callable[[FetchProgress], None]
```

## 7. 抽象接口

```python
class SearchProvider(ABC):
    @abstractmethod
    async def search(self, query: str, max_results: int) -> list[SearchResult]: ...

class WebFetcher(ABC):
    @abstractmethod
    async def fetch(self, url: str, timeout: int) -> str: ...
    @abstractmethod
    def can_handle(self, url: str) -> bool: ...
```

接口预留扩展点，未来可接入 Bing/SerpAPI/Tavily 等付费搜索引擎。

## 8. 公开API

```python
# 异步最简用法
results = await search_and_extract("大模型最新进展")

# 带进度反馈
results = await search_and_extract("大模型最新进展", on_progress=print)

# 仅搜索
results = await search("大模型最新进展")

# 仅抓取
content = await fetch_url("https://example.com")

# 同步封装
results = search_and_extract_sync("大模型最新进展", on_progress=print)
```

## 9. 进度反馈

### 库模式

通过 `on_progress` 回调，传入 `print` 即可打印，不传则静默执行。

输出示例：
```
[1/10] https://xxx.com/article1  [trafilatura] done    3280字
[3/10] https://xxx.com/article3  [trafilatura] short   120字 → fallback
[3/10] https://xxx.com/article3  [playwright]  done    2840字
```

### HTTP服务模式（SSE）

```
GET /api/search/stream?query=大模型&max_results=10

event: progress
data: {"index":1,"total":10,"url":"...","status":"done","content_length":3280}

event: result
data: [{"title":"...","url":"...","content":"..."}, ...]
```

## 10. HTTP服务

```
POST /api/search          — 搜索+抓取，一次性返回JSON
GET  /api/search/stream   — SSE实时推送进度+结果
POST /api/fetch           — 抓取单个URL
GET  /health              — 健康检查
```

启动：`python -m web_search.service --host 0.0.0.0 --port 8900`

## 11. 配置

```python
@dataclass
class SearchConfig:
    max_results: int = 10
    timeout: int = 15            # 单页面超时(秒)
    min_content_length: int = 200
    max_content_length: int = 20000
    user_agent: str = "Mozilla/5.0 ..."
    retry_count: int = 2
    headless: bool = True
    parallel_fallback: bool = False
```

## 12. 错误处理

- 单页面失败不阻塞整体，记录错误继续处理
- 每个页面独立超时保护
- 内容过短自动触发 Playwright 兜底
- Playwright 不可用时降级跳过，返回 warning
- 所有错误通过 `FetchProgress.error` 和 SSE error 事件上报

## 13. 工作量预估

- 代码量: 约600-800行Python
- 核心文件: 6-8个
- 开发周期: 1-2天
- 测试重点: trafilatura提取质量、Playwright兜底触发、并行正确性
