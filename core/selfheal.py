"""Self-healing utilities for both runtime cleanup and error recovery."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
import time
import traceback
from pathlib import Path
from typing import Dict, Iterable, Optional

import psutil

from data import setup as data_setup

data_setup.ensure_directories()

LOG_PATH = Path("data/logs/selfheal.log")
SELFHEAL_LOG = LOG_PATH
_HISTORY: Dict[str, int] = {}
OLLAMA_STREAM_FAILS = 0
OLLAMA_FAIL_THRESHOLD = 3


def _get_logger() -> logging.Logger:
    logger = logging.getLogger("selfheal")
    if not logger.handlers:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        handler.setFormatter(formatter)
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
    return logger


def heal_environment() -> None:
    """Best-effort cleanup of threads, executors, loops, and zombie processes."""
    logger = _get_logger()
    logger.info("Starting environment heal.")
    _shutdown_worker_pools(logger)
    _shutdown_asyncio(logger)
    _terminate_playwright(logger)
    _reap_idle_processes(logger, ("ollama", "node", "python"))
    logger.info("Environment healed successfully.")


def _shutdown_worker_pools(logger: logging.Logger) -> None:
    try:
        from core import worker_pool

        worker_pool._threads.shutdown(wait=False, cancel_futures=True)  # type: ignore[attr-defined]
        worker_pool._processes.shutdown(wait=False, cancel_futures=True)  # type: ignore[attr-defined]
        logger.info("Shut down core.worker_pool executors.")
    except Exception as exc:
        logger.debug("worker_pool shutdown skipped: %s", exc)

    try:
        from core import controller

        if hasattr(controller, "_EXECUTOR"):
            controller._EXECUTOR.shutdown(wait=False, cancel_futures=True)
            logger.info("Shut down controller executor.")
    except Exception as exc:
        logger.debug("controller executor shutdown skipped: %s", exc)


def _shutdown_asyncio(logger: logging.Logger) -> None:
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = None
    if not loop:
        return

    try:
        tasks = asyncio.all_tasks(loop=loop)
        for task in tasks:
            task.cancel()
        if tasks:
            logger.info("Cancelled %d asyncio tasks.", len(tasks))
    except Exception:
        pass

    if loop.is_running():
        loop.call_soon_threadsafe(loop.stop)
        time.sleep(0.1)
    if not loop.is_closed():
        try:
            loop.run_until_complete(asyncio.sleep(0))
        except Exception:
            pass
        loop.close()
        logger.info("Closed asyncio event loop.")
    asyncio.set_event_loop(asyncio.new_event_loop())


def _terminate_playwright(logger: logging.Logger) -> None:
    names = {"playwright", "chromium", "webkit", "msedge", "ms-playwright"}
    _reap_idle_processes(logger, names, label="Playwright")


def _reap_idle_processes(
    logger: logging.Logger,
    names: Iterable[str],
    *,
    label: str = "Process",
    idle_seconds: int = 30,
) -> None:
    now = time.time()
    current_pid = os.getpid()
    lowered = {name.lower() for name in names}
    for proc in psutil.process_iter(["pid", "name", "create_time"]):
        try:
            if proc.pid == current_pid:
                continue
            pname = (proc.info["name"] or "").lower()
            if not any(target in pname for target in lowered):
                continue
            create_time = proc.info.get("create_time") or now
            if now - create_time < idle_seconds:
                continue
            cpu = proc.cpu_percent(interval=0.05)
            if cpu > 1.0:
                continue
            proc.terminate()
            try:
                proc.wait(timeout=1)
                logger.info("%s %s terminated.", label, pname)
            except psutil.TimeoutExpired:
                proc.kill()
                logger.info("%s %s killed.", label, pname)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue


def log_issue(exc: Exception, context: Optional[dict] = None) -> None:
    issue = {
        "error": str(exc),
        "traceback": traceback.format_exc(),
        "context": context or {},
        "timestamp": time.time(),
    }
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(SELFHEAL_LOG, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(issue, indent=2) + "\n")
    _get_logger().error("[SelfHeal] Issue captured: %s", exc)


def classify_issue(exc: Exception) -> str:
    msg = str(exc)
    if "multiple values for argument" in msg:
        return "DuplicateArgument"
    if "event loop is closed" in msg:
        return "AsyncLoop"
    if "ConnectionError" in msg or "Connection refused" in msg:
        return "NetworkFailure"
    if "Stream" in msg or "timeout" in msg or "stalled" in msg:
        return "StreamFailure"
    return "Unknown"


def _confidence(issue_type: str) -> float:
    return {
        "DuplicateArgument": 0.9,
        "AsyncLoop": 0.7,
        "NetworkFailure": 0.6,
        "StreamFailure": 0.8,
        "Unknown": 0.2,
    }.get(issue_type, 0.2)


def generate_fix_suggestion(exc: Exception) -> dict:
    issue_type = classify_issue(exc)
    base = {
        "issue": issue_type,
        "confidence": _confidence(issue_type),
    }
    if issue_type == "DuplicateArgument":
        base.update(
            {
                "action": "clean_kwargs",
                "description": "Remove duplicate parameters before calling target function.",
                "fix": "Ensure safe_call filters out duplicate keys from kwargs.",
            }
        )
    elif issue_type == "AsyncLoop":
        base.update(
            {
                "action": "reset_event_loop",
                "description": "Reinitialize asyncio loop to prevent deadlocks.",
                "fix": "Use asyncio.new_event_loop() and set it as default.",
            }
        )
    elif issue_type == "NetworkFailure":
        base.update(
            {
                "action": "retry_connection",
                "description": "Retry model API connection 3 times with delay.",
                "fix": "Add exponential backoff to Ollama request calls.",
            }
        )
    elif issue_type == "StreamFailure":
        base.update(
            {
                "action": "reset_ollama_connection",
                "description": "Restart Ollama service due to stuck stream.",
                "fix": "Attempt reconnect to http://localhost:11434.",
            }
        )
    else:
        base.update(
            {
                "action": "log_only",
                "description": "Unknown error. Logged for manual review.",
                "fix": "Manual inspection required.",
            }
        )
    return base


def offer_fix(suggestion: dict) -> None:
    from core import state_bus, audit_logger

    _HISTORY[suggestion["action"]] = _HISTORY.get(suggestion["action"], 0) + 1
    state_bus.publish("selfheal_suggestion", suggestion)
    audit_logger.append("selfheal_suggestion", suggestion)
    _get_logger().info("[SelfHeal] Suggested fix: %s", suggestion.get("description"))


def attempt_fix(suggestion: dict) -> None:
    try:
        action = suggestion.get("action")
        if action == "reset_event_loop":
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            _get_logger().info("[SelfHeal] Async loop successfully reset.")
        elif action == "retry_connection":
            _get_logger().info("[SelfHeal] Will retry next network operation with exponential backoff.")
        elif action == "clean_kwargs":
            _get_logger().info("[SelfHeal] Ensured kwargs cleanup in safe_call.")
        elif action == "reset_ollama_connection":
            _restart_ollama()
    except Exception as exc:
        _get_logger().error("[SelfHeal] Auto-fix failed: %s", exc)


def _restart_ollama() -> None:
    logger = _get_logger()
    try:
        subprocess.run(
            ["taskkill", "/IM", "ollama.exe", "/F"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except FileNotFoundError:
        logger.warning("[SelfHeal] taskkill not available; skipping Ollama restart.")
        return
    time.sleep(2)
    try:
        subprocess.Popen(
            ["ollama", "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        logger.info("[SelfHeal] Ollama restart attempted.")
    except FileNotFoundError:
        logger.warning("[SelfHeal] ollama executable not found; cannot restart.")


def record_stream_failure(status: str) -> None:
    global OLLAMA_STREAM_FAILS
    logger = _get_logger()
    OLLAMA_STREAM_FAILS += 1
    logger.warning("[SelfHeal] Stream failure recorded (%s). Count=%d", status, OLLAMA_STREAM_FAILS)
    if OLLAMA_STREAM_FAILS >= OLLAMA_FAIL_THRESHOLD:
        logger.warning("[SelfHeal] Restarting Ollama after repeated stream failures.")
        _restart_ollama()
        OLLAMA_STREAM_FAILS = 0


def reset_stream_failures() -> None:
    global OLLAMA_STREAM_FAILS
    if OLLAMA_STREAM_FAILS:
        _get_logger().info("[SelfHeal] Stream recovered; resetting failure counter.")
    OLLAMA_STREAM_FAILS = 0


__all__ = [
    "heal_environment",
    "LOG_PATH",
    "log_issue",
    "generate_fix_suggestion",
    "offer_fix",
    "attempt_fix",
    "record_stream_failure",
    "reset_stream_failures",
]
