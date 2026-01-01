"""Browser automation utilities built on Playwright's sync API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List

from data import setup as data_setup

data_setup.ensure_directories()

try:  # pragma: no cover - optional dependency
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

ROOT_DIR = Path(__file__).resolve().parents[1]
SCREEN_DIR = ROOT_DIR / "data" / "screenshots"
SCREEN_DIR.mkdir(parents=True, exist_ok=True)


def open_url(url: str) -> Dict[str, List[str] | None]:
    """Open a URL and return a log entry for the action."""
    _ensure_playwright()
    logs: List[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**_launch_kwargs())
        page = browser.new_page()
        response = page.goto(url)
        title = page.title()
        status = response.status if response else "unknown"
        logs.append(f"Loaded {url} (status {status}, title '{title}')")
        browser.close()
    return {"logs": logs, "screenshot": None}


def capture_console_logs(url: str) -> Dict[str, List[str] | str | None]:
    """Capture console logs for a URL and take a screenshot."""
    _ensure_playwright()
    if sync_playwright is None:
        raise RuntimeError("Playwright is not installed.")

    logs: List[str] = []
    screenshot_path = SCREEN_DIR / f"browser_{_timestamp()}.png"

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**_launch_kwargs())
        page = browser.new_page()

        page.on("console", lambda msg: logs.append(f"{msg.type}: {msg.text}"))
        page.goto(url)
        page.screenshot(path=str(screenshot_path))
        browser.close()

    return {"logs": logs, "screenshot": str(screenshot_path)}


def take_screenshot(url: str, path: str | None = None) -> Dict[str, List[str] | str]:
    """Navigate to a URL and save a screenshot."""
    _ensure_playwright()
    screenshot_path = Path(path) if path else SCREEN_DIR / f"browser_{_timestamp()}.png"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**_launch_kwargs())
        page = browser.new_page()
        page.goto(url)
        page.screenshot(path=str(screenshot_path))
        browser.close()
    return {"logs": [f"Screenshot captured for {url}"], "screenshot": str(screenshot_path)}


def _ensure_playwright() -> None:
    if sync_playwright is None:
        raise RuntimeError("Playwright is not installed. Install playwright to use browser tools.")


def _launch_kwargs() -> Dict[str, object]:
    executable_path = os.getenv("BROWSER_PATH")
    kwargs: Dict[str, object] = {"headless": True}
    if executable_path:
        kwargs["executable_path"] = executable_path
    return kwargs


def _timestamp() -> str:
    from datetime import datetime

    return datetime.utcnow().strftime("%Y%m%d_%H%M%S")


__all__ = ["open_url", "capture_console_logs", "take_screenshot"]
