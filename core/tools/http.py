"""HTTP tool that supports GET/POST with retries."""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

import requests

from . import BaseTool, ToolResult


class HTTPTool(BaseTool):
    name = "http"

    def __init__(self, max_attempts: int = 3, backoff_factor: float = 0.5, timeout: int = 30, session: Optional[requests.Session] = None) -> None:
        self.max_attempts = max(1, max_attempts)
        self.backoff_factor = backoff_factor
        self.timeout = timeout
        self.session = session or requests.Session()

    def run(self, payload: Dict[str, Any]) -> ToolResult:
        method = (payload.get("method") or "GET").upper()
        url = payload.get("url")
        if not url:
            return self._failure("HTTP_URL_MISSING", "Field 'url' is required.")

        retries = int(payload.get("retries", self.max_attempts))
        timeout = payload.get("timeout") or self.timeout
        headers = payload.get("headers") or {}
        params = payload.get("params") or None
        data = payload.get("data")
        json_payload = payload.get("json")
        logs = []

        for attempt in range(1, retries + 1):
            try:
                response = self.session.request(
                    method,
                    url,
                    headers=headers,
                    params=params,
                    data=data,
                    json=json_payload,
                    timeout=timeout,
                )
                payload_out = {
                    "status": response.status_code,
                    "headers": dict(response.headers),
                    "text": response.text,
                }
                try:
                    payload_out["json"] = response.json()
                except ValueError:
                    payload_out["json"] = None
                logs.append(f"{method} {url} -> {response.status_code}")
                return self._success(payload_out, logs=logs)
            except requests.RequestException as exc:
                logs.append(f"Attempt {attempt} failed: {exc}")
                if attempt == retries:
                    return self._failure("HTTP_REQUEST_FAILED", "HTTP request failed after retries.", {"url": url, "method": method}, logs=logs)
                sleep_for = self.backoff_factor * (2 ** (attempt - 1))
                time.sleep(sleep_for)


__all__ = ["HTTPTool"]
