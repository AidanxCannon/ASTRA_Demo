"""Simple in-memory queue for tracking pending controller tasks."""

from __future__ import annotations

import logging
from typing import List

PENDING_TASKS: List[str] = []


def add_pending(description: str) -> None:
    if not description:
        return
    if len(PENDING_TASKS) >= 10:
        removed = PENDING_TASKS.pop(0)
        logging.warning("Dropped stale task: %s", removed)
    PENDING_TASKS.append(description)


def complete(description: str) -> None:
    if description in PENDING_TASKS:
        PENDING_TASKS.remove(description)


def snapshot() -> List[str]:
    return list(PENDING_TASKS)


__all__ = ["add_pending", "complete", "snapshot"]
