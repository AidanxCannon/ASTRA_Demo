"""Reflection utilities that help ASTRA improve between actions."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from core import brain
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT_DIR / "data" / "logs" / "reflections.log"


def evaluate_result(action_result: dict) -> str:
    """Decide whether an action succeeded or needs a retry."""
    if action_result.get("success"):
        return "Action succeeded."
    stderr = action_result.get("stderr")
    if stderr:
        return f"Issues detected: {stderr[:200]}"
    return "Outcome unclear; consider retry."


def generate_new_strategy(goal: str, previous_attempts: str) -> str:
    """Ask the reasoning engine for a better plan."""
    prompt = (
        "ASTRA encountered difficulty completing part of a goal. "
        "Given the overall goal and the recent attempt, suggest a revised strategy in 2-3 steps."
        f"\nGoal: {goal}\nPrevious attempt: {previous_attempts}\nStrategy:"
    )
    return brain.think(prompt, task_type="planning")


def record_reflection(goal: str, feedback: str) -> None:
    """Persist reflection text to the reflections log."""
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "goal": goal,
        "feedback": feedback,
    }
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


__all__ = ["evaluate_result", "generate_new_strategy", "record_reflection"]

