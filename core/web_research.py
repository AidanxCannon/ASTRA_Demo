"""Safe, throttled web research utilities."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import List, Dict

CFG = Path("data/config/web_guard.json")
DEFAULT = {
    "allow_domains": ["duckduckgo.com", "developer.mozilla.org", "docs.python.org"],
    "delay_ms": 500,
    "max_pages": 3,
}


def _load_guard() -> dict:
    if CFG.exists():
        try:
            return json.loads(CFG.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    CFG.parent.mkdir(parents=True, exist_ok=True)
    CFG.write_text(json.dumps(DEFAULT, indent=2), encoding="utf-8")
    return DEFAULT.copy()


def _allowed(url: str, allow_domains: List[str]) -> bool:
    return any(domain in url for domain in allow_domains)


def search_and_summarize(query: str) -> List[Dict[str, str]]:
    guard = _load_guard()
    from playwright.sync_api import sync_playwright
    results: List[Dict[str, str]] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"https://duckduckgo.com/?q={query}")
        time.sleep(guard["delay_ms"] / 1000)
        links = page.query_selector_all("a.result__a")[: guard["max_pages"]]
        for anchor in links:
            url = anchor.get_attribute("href") or ""
            if not url or not _allowed(url, guard["allow_domains"]):
                continue
            page.goto(url)
            time.sleep(guard["delay_ms"] / 1000)
            try:
                text = page.inner_text("body")[:4000]
            except Exception:
                continue
            results.append({"url": url, "excerpt": text[:1000]})
        browser.close()
    return results


__all__ = ["search_and_summarize"]
