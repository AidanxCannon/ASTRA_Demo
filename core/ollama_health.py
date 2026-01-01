"""Health checks for the local Ollama service."""

from __future__ import annotations

import logging
import socket
import time


def model_ready(host: str = "127.0.0.1", port: int = 11434, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception:
        return False


def wait_for_model(retries: int = 3) -> bool:
    for attempt in range(retries):
        if model_ready():
            return True
        time.sleep(0.5 * (2**attempt))
    logging.warning("Ollama not reachable after retries")
    return False


__all__ = ["model_ready", "wait_for_model"]
