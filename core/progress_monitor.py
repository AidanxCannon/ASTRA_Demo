"""Lightweight heartbeat to keep UI progress indicators moving."""

from __future__ import annotations

import logging
import time
from typing import Dict, Optional

from core import state_bus

_last_tick: Dict[str, float] = {}
_progress: Dict[str, int] = {}
_INTERVAL_SEC = 0.5
_STEP = 2


def start(task_id: Optional[str]) -> None:
    if not task_id:
        return
    _last_tick[task_id] = time.time()
    _progress[task_id] = 0


def tick(task_id: Optional[str]) -> int:
    if not task_id:
        return 0
    now = time.time()
    last = _last_tick.get(task_id, 0.0)
    if now - last >= _INTERVAL_SEC:
        value = (_progress.get(task_id, 0) + _STEP) % 100
        _progress[task_id] = value
        _last_tick[task_id] = now
        logging.info("[Progress] working... %s%% (%s)", value, task_id)
        state_bus.publish(
            "progress_update",
            {"task_id": task_id, "percent": value, "status": "working"},
        )
    return _progress.get(task_id, 0)


def finish(task_id: Optional[str], status: str = "complete") -> None:
    if not task_id:
        return
    percent = 100 if status == "complete" else _progress.get(task_id, 0)
    state_bus.publish(
        "progress_update",
        {"task_id": task_id, "percent": percent or 0, "status": status},
    )
    _progress.pop(task_id, None)
    _last_tick.pop(task_id, None)


def peek(task_id: Optional[str]) -> Optional[int]:
    if not task_id:
        return None
    return _progress.get(task_id)


__all__ = ["start", "tick", "finish", "peek"]
