"""Utility metrics derived from trace logs to support reflections."""

from __future__ import annotations

from datetime import datetime
from typing import Iterable, List, Mapping


def _normalize_trace(trace: Iterable[Mapping[str, str]]) -> List[Mapping[str, str]]:
    return [dict(entry) for entry in trace]


def count_actions(trace: Iterable[Mapping[str, str]]) -> int:
    """Count how many action entries appeared in the trace."""
    entries = _normalize_trace(trace)
    return sum(1 for entry in entries if entry.get("type") == "action")


def avg_thought_length(trace: Iterable[Mapping[str, str]]) -> float:
    """Average character length of thought entries."""
    entries = [entry for entry in _normalize_trace(trace) if entry.get("type") == "thought"]
    if not entries:
        return 0.0
    total = sum(len(entry.get("text", "")) for entry in entries)
    return total / len(entries)


def total_duration(trace: Iterable[Mapping[str, str]]) -> float:
    """Total time in seconds between first and last trace entry."""
    entries = _normalize_trace(trace)
    if not entries:
        return 0.0
    try:
        times = [datetime.fromisoformat(entry["timestamp"]) for entry in entries if entry.get("timestamp")]
    except ValueError:
        return 0.0
    if len(times) < 2:
        return 0.0
    return (max(times) - min(times)).total_seconds()


def success_ratio(trace: Iterable[Mapping[str, str]]) -> float:
    """Ratio of successful decisions to total decisions."""
    decisions = [entry for entry in _normalize_trace(trace) if entry.get("type") == "decision"]
    if not decisions:
        return 0.0
    successes = sum(
        1
        for entry in decisions
        if entry.get("text", "").lower().startswith("success") or entry.get("text", "").lower() == "success"
    )
    return successes / len(decisions)


__all__ = ["count_actions", "avg_thought_length", "total_duration", "success_ratio"]
