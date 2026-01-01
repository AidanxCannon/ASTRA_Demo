"""Advanced Playwright-based browser agent for ASTRA."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable, Dict, Optional

from data import setup as data_setup

data_setup.ensure_directories()

try:  # pragma: no cover
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None  # type: ignore

ROOT_DIR = Path(__file__).resolve().parents[1]
SCREEN_DIR = ROOT_DIR / "data" / "screenshots"
SCREEN_DIR.mkdir(parents=True, exist_ok=True)


def open_url(url: str) -> Dict[str, str]:
    """Open a URL and report title/status."""
    def action(page):
        response = page.goto(url)
        return {
            "url": url,
            "title": page.title(),
            "status": response.status if response else None,
        }

    return _with_browser(action)


def capture_logs_and_console(url: str) -> Dict[str, list]:
    """Capture console logs for a page."""
    def action(page):
        logs: list[str] = []
        page.on("console", lambda msg: logs.append(f"{msg.type}: {msg.text}"))
        page.goto(url)
        return {"url": url, "logs": logs}

    return _with_browser(action)


def extract_visible_text(url: str) -> Dict[str, str]:
    """Pull visible text content from a page."""
    def action(page):
        page.goto(url)
        text = page.inner_text("body")
        return {"url": url, "text": text}

    return _with_browser(action)


def evaluate_script(url: str, script: str) -> Dict[str, str]:
    """Evaluate custom JS on the target URL."""
    def action(page):
        page.goto(url)
        result = page.evaluate(script)
        return {"url": url, "result": result}

    return _with_browser(action)


def take_screenshot(url: str, filename: Optional[str] = None) -> Dict[str, str]:
    """Capture a screenshot and save it under data/screenshots."""
    screenshot_path = SCREEN_DIR / (filename or f"agent_{_timestamp()}.png")

    def action(page):
        page.goto(url)
        page.screenshot(path=str(screenshot_path))
        return {"url": url, "screenshot": str(screenshot_path)}

    return _with_browser(action)


def _with_browser(action: Callable) -> Dict:
    if sync_playwright is None:
        raise RuntimeError("Playwright is not installed.")

    executable = os.getenv("BROWSER_PATH")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=executable)
        page = browser.new_page()
        result = action(page)
        browser.close()
    return result


def _timestamp() -> str:
    from datetime import datetime

    return datetime.utcnow().strftime("%Y%m%d_%H%M%S")


__all__ = [
    "open_url",
    "capture_logs_and_console",
    "extract_visible_text",
    "evaluate_script",
    "take_screenshot",
]

