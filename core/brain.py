"""Interface to local Ollama models used by ASTRA."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from typing import Callable, Dict, Optional, TYPE_CHECKING, AsyncGenerator

import httpx
import psutil

if TYPE_CHECKING:
    from core.personality import PersonalityProfile

from core import perf_tuning
from core.ollama_health import wait_for_model

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
DEFAULT_MODEL = (os.getenv("DEFAULT_MODEL") or "").strip()
STALL_THRESHOLD_SEC = 5.0

logger = logging.getLogger(__name__)

QUICK_TASKS = {"chat", "clarify", "greeting"}
CODE_TASKS = {"code", "debug", "develop"}

_CHAT_HISTORY: list[tuple[str, str]] = []


def select_model(task: str = "general", prompt: str = "") -> str:
    if DEFAULT_MODEL:
        return DEFAULT_MODEL
    words = len(prompt.split())
    load = psutil.cpu_percent(interval=0.2)
    task = (task or "general").lower()
    if task in QUICK_TASKS or words < 30:
        return "phi3:3.8b"
    if task in CODE_TASKS:
        return "codellama:7b-instruct-q4_K_M"
    if load > 85:
        return "phi3:3.8b"
    return "mistral:7b-instruct-q4_K_M"


async def stream_chat_response(
    prompt: str,
    task: str = "general",
    model: Optional[str] = None,
    task_id: Optional[str] = None,
) -> AsyncGenerator[Dict[str, str], None]:
    """Async bridge to Ollama's streaming API."""
    if not wait_for_model():
        offline_msg = "[Ollama not reachable – running in simulation mode]"
        yield {"status": "error", "partial": offline_msg}
        yield {"status": "flushed", "partial": offline_msg}
        return

    model_name = model or select_model(task, prompt)
    payload = {
        "model": model_name,
        "prompt": prompt,
        "temperature": 0.4,
        "num_ctx": 2048,
        "num_predict": 512,
        "stream": True,
    }
    last_chunk = time.time()
    try:
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream("POST", OLLAMA_URL, json=payload) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    logger.debug("Raw stream line: %s", line)
                    if not line:
                        if time.time() - last_chunk > STALL_THRESHOLD_SEC:
                            yield {"status": "stalled", "partial": ""}
                            last_chunk = time.time()
                        await asyncio.sleep(0.05)
                        continue
                    if line.startswith("data:"):
                        line = line[5:].strip()
                    last_chunk = time.time()
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        logging.warning("[Ollama] Malformed chunk: %.60s", line)
                        yield {"status": "streaming", "partial": line}
                        continue
                    token = data.get("response", "")
                    if token:
                        logger.debug("Stream token: %s", token)
                        yield {"status": "streaming", "partial": token}
                    if data.get("done"):
                        yield {"status": "complete", "partial": ""}
                        break
    except httpx.HTTPStatusError as exc:
        logging.error("[Ollama] HTTP %s (task_id=%s)", exc.response.status_code, task_id)
        yield {"status": "error", "partial": f"[HTTP {exc.response.status_code}]"}
    except httpx.ConnectError:
        logging.error("[Ollama] Connection error (task_id=%s)", task_id)
        yield {"status": "connection_error", "partial": ""}
    except Exception as exc:
        logging.exception("[Ollama] Stream error: %s", exc)
        yield {"status": "error", "partial": ""}
    finally:
        yield {"status": "flushed", "partial": ""}


def think_stream(
    prompt: str,
    task: str = "general",
    update_callback: Optional[Callable[[str], None]] = None,
    timeout: int = 120,
) -> str:
    async def _collect() -> str:
        buffer: list[str] = []
        async for event in stream_chat_response(prompt, task=task):
            status = event.get("status")
            token = event.get("partial", "")
            if status == "streaming" and token:
                buffer.append(token)
                if update_callback:
                    update_callback(token)
            if status in {"timeout", "error", "connection_error"}:
                break
        return "".join(buffer).strip()

    return asyncio.run(_collect())


def think(
    prompt: str,
    task_type: str = "general",
    model: str | None = None,
    personality: Optional["PersonalityProfile"] = None,
    context: Optional[str] = None,
    timeout: int = 90,
) -> str:
    merged_context = _merge_context(context, _history_context())
    enriched_prompt = _compose_prompt(prompt, personality, merged_context)
    buffer: list[str] = []

    def collector(chunk: str) -> None:
        buffer.append(chunk)

    text = think_stream(enriched_prompt, task=task_type, update_callback=collector, timeout=timeout)
    if not buffer:
        buffer.append(text)
    final = "".join(buffer).strip()
    _record_history(prompt, final)
    return final


def _compose_prompt(
    prompt: str,
    personality: Optional["PersonalityProfile"],
    context: Optional[str],
) -> str:
    sections = []
    if personality:
        sections.append("### Personality Profile\n" + personality.summarize_profile())
    if context:
        sections.append("### Context\n" + context)
    sections.append("### Instruction\n" + prompt)
    return "\n\n".join(sections)


def _merge_context(context: Optional[str], history_block: Optional[str]) -> Optional[str]:
    segments = []
    if history_block:
        segments.append("### Recent History\n" + history_block)
    if context:
        segments.append(context)
    if segments:
        return "\n\n".join(segments)
    return None


def _record_history(prompt: str, response: str) -> None:
    if not prompt or not response:
        return
    _CHAT_HISTORY.append((prompt.strip(), response.strip()))
    if len(_CHAT_HISTORY) > perf_tuning.MAX_CHAT_HISTORY:
        del _CHAT_HISTORY[:-perf_tuning.MAX_CHAT_HISTORY]


def _history_context() -> Optional[str]:
    if not _CHAT_HISTORY:
        return None
    lines = []
    for idx, (prompt, reply) in enumerate(_CHAT_HISTORY[-perf_tuning.MAX_CHAT_HISTORY :], start=1):
        lines.append(f"{idx}. User: {prompt}")
        lines.append(f"   ASTRA: {reply}")
    return "\n".join(lines[-perf_tuning.MAX_CHAT_HISTORY * 2 :])


def trim_chat_history() -> None:
    if len(_CHAT_HISTORY) > perf_tuning.MAX_CHAT_HISTORY:
        del _CHAT_HISTORY[:-perf_tuning.MAX_CHAT_HISTORY]


def _extract_chunk(raw: bytes) -> str:
    text = raw.decode("utf-8")
    text = text.strip()
    if not text:
        return ""
    if text.startswith("data:"):
        text = text[5:].strip()
    if text in {"[DONE]", ""}:
        return ""
    try:
        payload = json.loads(text)
        return payload.get("response", "") or ""
    except json.JSONDecodeError:
        return text


__all__ = [
    "think",
    "think_stream",
    "stream_chat_response",
    "select_model",
    "trim_chat_history",
]
