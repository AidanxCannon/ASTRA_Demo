"""Local research assistant using Playwright and local models."""

from __future__ import annotations

from typing import Dict, List

from core import brain
from data import setup as data_setup

data_setup.ensure_directories()

try:  # pragma: no cover
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None  # type: ignore


def search_web(query: str, results: int = 3) -> List[Dict[str, str]]:
    """Perform a DuckDuckGo search and return the first results."""
    if sync_playwright is None:
        raise RuntimeError("Playwright is not installed.")

    with sync_playwright() as playwright:
        browser = playwright.firefox.launch(headless=True)
        page = browser.new_page()
        page.goto(f"https://duckduckgo.com/?q={query}")
        page.wait_for_selector("#links")
        items = page.query_selector_all(".result__body")
        output = []
        for item in items[:results]:
            title = item.query_selector("a.result__a").inner_text()
            url = item.query_selector("a.result__a").get_attribute("href")
            snippet = item.query_selector(".result__snippet").inner_text()
            output.append({"title": title, "url": url, "snippet": snippet})
        browser.close()
    return output


def summarize_page(url: str) -> str:
    """Extract page text and summarize it."""
    text = _extract_text(url)
    prompt = f"Summarize the following web page:\n{text[:5000]}"
    return brain.think(prompt, task_type="analysis", model="llama3:8b")


def collect_sources(query: str, n: int = 3) -> Dict[str, str]:
    """Return a dictionary of URL to summary for the search results."""
    results = search_web(query, results=n)
    summaries = {}
    for result in results:
        summaries[result["url"]] = summarize_page(result["url"])
    return summaries


def _extract_text(url: str) -> str:
    if sync_playwright is None:
        raise RuntimeError("Playwright is not installed.")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url)
        text = page.inner_text("body")
        browser.close()
    return text


__all__ = ["search_web", "summarize_page", "collect_sources"]
