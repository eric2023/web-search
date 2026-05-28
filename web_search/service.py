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
from web_search.models import FetchProgress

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
            "url": r.url,
            "title": r.title,
            "content": r.content,
            "fetcher": r.fetcher,
            "fetch_time_ms": r.fetch_time_ms,
        })
    await queue.put(None)


def main():
    parser = argparse.ArgumentParser(description="Web Search HTTP Service")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8900)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    uvicorn.run(
        "web_search.service:create_app",
        host=args.host,
        port=args.port,
        factory=True,
    )


if __name__ == "__main__":
    main()
