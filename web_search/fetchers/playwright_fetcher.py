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
