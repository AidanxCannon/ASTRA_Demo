"""Progress tracking utilities for live streaming updates."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from core import state_bus


@dataclass
class _ProgressState:
    goal: str
    chars: int = 0
    percent: int = 0
    status: str = "working"


_TRACKER: Dict[str, _ProgressState] = {}
_TARGET_CHARS = 600  # heuristics for 100%


def start(task_id: str, goal: str = "") -> None:
    _TRACKER[task_id] = _ProgressState(goal=goal, percent=0, status="working")
    _publish(task_id)


def bump(task_id: str, delta_chars: int) -> None:
    state = _TRACKER.get(task_id)
    if not state:
        return
    state.chars += delta_chars
    estimate = min(95, int((state.chars / max(1, _TARGET_CHARS)) * 100))
    if estimate > state.percent:
        state.percent = estimate
        _publish(task_id)


def update(task_id: str, percent: int) -> None:
    state = _TRACKER.get(task_id)
    if not state:
        return
    state.percent = max(state.percent, min(percent, 99))
    _publish(task_id)


def finish(task_id: str) -> None:
    state = _TRACKER.setdefault(task_id, _ProgressState(goal=""))
    state.percent = 100
    state.status = "complete"
    _publish(task_id)
    _TRACKER.pop(task_id, None)


def _publish(task_id: str) -> None:
    state = _TRACKER.get(task_id)
    if not state:
        return
    state_bus.publish(
        "progress_update",
        {
            "task_id": task_id,
            "goal": state.goal,
            "percent": state.percent,
            "status": state.status,
        },
    )


__all__ = ["start", "bump", "update", "finish"]
