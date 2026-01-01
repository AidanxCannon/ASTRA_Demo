"""Web research helpers built on top of the HTTP tool."""

from __future__ import annotations

import asyncio
import html
import re
from collections import OrderedDict
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse, parse_qs, unquote

from bs4 import BeautifulSoup

try:  # Optional dependency; only needed when USE_OFFLINE_MODE = False
    import aiohttp
except Exception:  # pragma: no cover - aiohttp optional
    aiohttp = None

from . import BaseTool, ToolResult
from .http import HTTPTool


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: List[str] = []

    def handle_data(self, data: str) -> None:
        cleaned = data.strip()
        if cleaned:
            self.parts.append(cleaned)

    def get_text(self) -> str:
        return " ".join(self.parts)


USE_OFFLINE_MODE = False
"""
Flip to False to enable live DuckDuckGo/Wikipedia scraping on a host with
network access and aiohttp installed.
"""

_OFFLINE_SOURCES = [
    {
        "title": "Design a Jarvis-style AI assistant",
        "url": "https://offline.local/jarvis-overview",
        "provider": "offline",
    },
    {
        "title": "Voice pipeline architecture",
        "url": "https://offline.local/voice-architecture",
        "provider": "offline",
    },
    {
        "title": "Automation hooks catalog",
        "url": "https://offline.local/automation-hooks",
        "provider": "offline",
    },
    {
        "title": "Security considerations for home assistants",
        "url": "https://offline.local/security-basics",
        "provider": "offline",
    },
]

_OFFLINE_ARTICLES = {
    "https://offline.local/jarvis-overview": (
        "Jarvis-style assistants blend natural language understanding, planning engines, and device control APIs. "
        "Key components include intent routers, memory stores, and continuous learning loops that adapt to new tasks."
    ),
    "https://offline.local/voice-architecture": (
        "The voice pipeline typically flows from wake word detection into streaming ASR, intent parsing, response "
        "generation, and TTS playback. Latency budgets under one second keep conversations natural."
    ),
    "https://offline.local/automation-hooks": (
        "Automation hooks expose routines for email triage, scheduling, and code execution. A capability registry "
        "lets the assistant pick the right tool for the job while maintaining audit logs."
    ),
    "https://offline.local/security-basics": (
        "Security requires sandboxed execution, least-privilege tokens, and transparent consent dialogs. "
        "Users should be able to revoke capabilities at any time."
    ),
}


class WebTool(BaseTool):
    name = "web"

    def __init__(self, http_tool: Optional[HTTPTool] = None, default_providers: Optional[List[str]] = None) -> None:
        self.http = http_tool or HTTPTool()
        self.providers = default_providers or ["duckduckgo", "wikipedia"]

    def run(self, payload: Dict[str, Any]) -> ToolResult:
        action = (payload.get("action") or "search").lower()
        if action == "search":
            query = payload.get("query")
            if not query:
                return self._failure("WEB_QUERY_MISSING", "Field 'query' is required for search.")
            limit = int(payload.get("limit", 5))
            providers = payload.get("providers") or self.providers
            return self._success({"results": self._search(query, limit, providers)})
        if action == "scrape":
            url = payload.get("url")
            if not url:
                return self._failure("WEB_URL_MISSING", "Field 'url' is required for scrape.")
            return self._scrape(url)
        if action == "extract":
            html_content = payload.get("html")
            if not html_content:
                url = payload.get("url")
                if not url:
                    return self._failure("WEB_EXTRACT_SOURCE", "Provide either 'html' or 'url'.")
                scrape_result = self._scrape(url)
                if not scrape_result.ok:
                    return scrape_result
                html_content = scrape_result.data.get("text", "")
            return self._success({"content": self._extract_text(html_content)})
        return self._failure("WEB_UNKNOWN_ACTION", f"Unsupported action '{action}'.")

    def _search(self, query: str, limit: int, providers: List[str]) -> List[Dict[str, str]]:
        if USE_OFFLINE_MODE:
            return _offline_search(query, limit)
        return _run_sync(search(query, limit))

    def _search_duckduckgo(self, query: str, limit: int) -> List[Dict[str, str]]:
        response = self.http.run(
            {
                "method": "GET",
                "url": "https://duckduckgo.com/html",
                "params": {"q": query},
                "headers": {"User-Agent": "astra-bot/1.0"},
            }
        )
        if not response.ok or not response.data:
            return []
        html_text = response.data.get("text") or ""
        link_pattern = re.compile(
            r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>.*?<a[^>]+class="result__snippet"[^>]*>(.*?)</a>',
            re.IGNORECASE | re.DOTALL,
        )
        fallback_pattern = re.compile(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.IGNORECASE | re.DOTALL)
        results = []
        for match in link_pattern.finditer(html_text):
            url = html.unescape(match.group(1))
            title = re.sub("<.*?>", "", html.unescape(match.group(2)))
            snippet = re.sub("<.*?>", "", html.unescape(match.group(3)))
            results.append(
                {
                    "title": title.strip() or url,
                    "url": url,
                    "snippet": snippet.strip(),
                    "provider": "duckduckgo",
                }
            )
            if len(results) >= limit:
                break
        if not results:
            for match in fallback_pattern.finditer(html_text):
                url = html.unescape(match.group(1))
                title = re.sub("<.*?>", "", html.unescape(match.group(2)))
                results.append({"title": title.strip() or url, "url": url, "snippet": "", "provider": "duckduckgo"})
                if len(results) >= limit:
                    break
        return results

    def _search_wikipedia(self, query: str, limit: int) -> List[Dict[str, str]]:
        response = self.http.run(
            {
                "method": "GET",
                "url": "https://en.wikipedia.org/w/api.php",
                "params": {"action": "query", "list": "search", "srsearch": query, "format": "json", "utf8": 1},
            }
        )
        if not response.ok or not isinstance(response.data, dict):
            return []
        payload = response.data or {}
        pages = (payload.get("json") or {}).get("query", {}).get("search", [])
        results = []
        for page in pages[:limit]:
            title = page.get("title")
            snippet = re.sub("<.*?>", "", page.get("snippet", ""))
            url = f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
            results.append({"title": title, "url": url, "snippet": snippet, "provider": "wikipedia"})
        return results

    def _scrape(self, url: str) -> ToolResult:
        if USE_OFFLINE_MODE:
            key = url.split("?", 1)[0]
            text = _OFFLINE_ARTICLES.get(key, "")
            return self._success({"url": url, "text": text, "status": 200})
        text = _run_sync(scrape(url))
        if not text:
            return self._failure("WEB_SCRAPE_FAILED", f"No readable content at {url}")
        return self._success({"url": url, "text": text, "status": 200})

    def _extract_text(self, html_content: str) -> str:
        parser = _TextExtractor()
        parser.feed(html_content)
        return parser.get_text()

    def _parse_document(self, url: str, html_text: str) -> Dict[str, Any]:
        soup = BeautifulSoup(html_text, "html.parser")
        title = (soup.title.string.strip() if soup.title and soup.title.string else url)
        author = self._meta_content(soup, ["author", "dc.creator", "article:author", "byline"])
        published = self._meta_content(soup, ["article:published_time", "date", "pubdate"])
        paragraphs = []
        for tag in soup.find_all(["p", "li"]):
            text = tag.get_text(" ", strip=True)
            if len(text.split()) >= 5:
                paragraphs.append(text)
        clean_text = " ".join(paragraphs)
        links: List[str] = []
        for anchor in soup.find_all("a", href=True):
            href = anchor["href"].strip()
            if href.startswith("#"):
                continue
            absolute = urljoin(url, href)
            if absolute.startswith("http"):
                links.append(absolute)
        return {
            "url": url,
            "title": title,
            "author": author,
            "published": published,
            "clean_text": clean_text,
            "links": links,
        }

    def _meta_content(self, soup: BeautifulSoup, keys: List[str]) -> Optional[str]:
        lowered = [key.lower() for key in keys]
        for meta in soup.find_all("meta"):
            name = (meta.get("name") or meta.get("property") or meta.get("itemprop") or "").lower()
            if name in lowered:
                content = meta.get("content")
                if content:
                    return content.strip()
        time_tag = soup.find("time")
        if time_tag and time_tag.get("datetime"):
            return time_tag["datetime"]
        return None


async def search(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    """Asynchronous search helper with offline fallback."""
    normalized = query.strip()
    if USE_OFFLINE_MODE or aiohttp is None:
        if not USE_OFFLINE_MODE and aiohttp is None:
            print("[WEB] aiohttp not installed; falling back to offline search.")
        await asyncio.sleep(0.2)
        return _offline_search(normalized, max_results)
    return await _online_search(normalized, max_results)


async def scrape(url: str) -> str:
    """Asynchronous scraper with offline fallback."""
    if USE_OFFLINE_MODE or aiohttp is None:
        if not USE_OFFLINE_MODE and aiohttp is None:
            print("[WEB] aiohttp not installed; falling back to offline scrape.")
        await asyncio.sleep(0.2)
        key = url.split("?", 1)[0]
        return _OFFLINE_ARTICLES.get(key, "Offline content not available for this source.")
    return await _online_scrape(url)


def _offline_search(query: str, max_results: int) -> List[Dict[str, str]]:
    slug = re.sub(r"[^a-z0-9]+", "-", query.lower()).strip("-") or "assistant"
    base = []
    for source in _OFFLINE_SOURCES:
        entry = dict(source)
        entry["title"] = f"{query} — {entry['title']}"
        entry["url"] = f"{entry['url']}?topic={slug}"
        entry["snippet"] = f"{source['title']} overview for {query}"
        base.append(entry)
    return base[:max_results]


def _normalize_url(raw: str) -> str:
    if raw.startswith("//"):
        raw = "https:" + raw
    if "duckduckgo.com/l/?" in raw and "uddg=" in raw:
        parsed = urlparse(raw)
        target = parse_qs(parsed.query).get("uddg", [None])[0]
        if target:
            raw = unquote(target)
    if raw.startswith("//"):
        raw = "https:" + raw
    if not raw.startswith("http"):
        raw = "https://" + raw.lstrip("/")
    return raw


async def _online_search(query: str, max_results: int) -> List[Dict[str, str]]:
    """Perform a live DuckDuckGo HTML scrape."""
    results: List[Dict[str, str]] = []
    if aiohttp is None:  # pragma: no cover - defensive
        print("[WEB] aiohttp missing; cannot run live search.")
        return results
    params = {"q": query}
    headers = {"User-Agent": "Mozilla/5.0 (ASTRA Research Assistant)"}
    print(f"[WEB] Searching DuckDuckGo for: {query}")
    try:
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get("https://duckduckgo.com/html/", params=params, timeout=10) as resp:
                if resp.status != 200:
                    print(f"[WEB] Search HTTP error: {resp.status}")
                    return results
                text = await resp.text()
    except Exception as exc:
        print(f"[WEB] Search error: {exc}")
        return results
    soup = BeautifulSoup(text, "html.parser")
    for card in soup.select("div.result")[:max_results]:
        anchor = card.select_one("a.result__a")
        snippet_node = card.select_one(".result__snippet")
        if not anchor:
            continue
        title = (anchor.text or "").strip()
        raw_url = (anchor.get("href") or "").strip()
        url = _normalize_url(raw_url)
        snippet = (snippet_node.text or "").strip() if snippet_node else ""
        if title and url:
            results.append({"title": title, "url": url, "snippet": snippet, "provider": "duckduckgo"})
    print(f"[WEB] Found {len(results)} results")
    return results


async def _online_scrape(url: str) -> str:
    """Fetch and return readable paragraph text from a URL."""
    if aiohttp is None:  # pragma: no cover - defensive
        return ""
    headers = {"User-Agent": "Mozilla/5.0 (ASTRA Research Assistant)"}
    print(f"[WEB] Scraping content from: {url}")
    try:
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(url, timeout=10) as resp:
                if resp.status != 200:
                    print(f"[WEB] Scrape HTTP error {resp.status} for {url}")
                    return ""
                html_text = await resp.text()
    except Exception as exc:
        print(f"[WEB] Scrape error: {exc}")
        return ""
    soup = BeautifulSoup(html_text, "html.parser")
    paragraphs = []
    for p in soup.find_all("p"):
        text = p.get_text(" ", strip=True)
        if len(text.split()) >= 5:
            paragraphs.append(text)
        if sum(len(chunk) for chunk in paragraphs) > 1500:
            break
    combined = " ".join(paragraphs)
    print("[WEB] Completed successfully" if combined else "[WEB] No readable content found.")
    return combined or ""


__all__ = ["WebTool", "search", "scrape", "USE_OFFLINE_MODE"]


def _run_sync(coro):
    """Execute coroutine from sync context, even if a loop is already running."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    new_loop = asyncio.new_event_loop()
    try:
        return new_loop.run_until_complete(coro)
    finally:
        new_loop.close()
