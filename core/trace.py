"""Thought/action tracing utilities for ASTRA."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional

from data import setup as data_setup

from core import policy, state_bus

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
TRACE_LOG_DIR = ROOT_DIR / "data" / "logs" / "trace"
TRACE_LOG_DIR.mkdir(parents=True, exist_ok=True)


class ThoughtTracer:
    """Persists thought/action history per task for live oversight."""

    def __init__(self) -> None:
        self._current_task_id: Optional[str] = None
        self._lock = Lock()

    def start_session(self, task_id: str) -> Path:
        if not task_id:
            raise ValueError("task_id is required to start a tracing session")
        with self._lock:
            self._current_task_id = task_id
        self._log_entry(task_id, None, "session_start", "Trace session started.")
        return self._log_path(task_id)

    def add_thought(self, step_id: str, text: str) -> None:
        task_id = self._require_session()
        entry = self._log_entry(task_id, step_id, "thought", text)
        if policy.must_show_reasoning():
            state_bus.publish("thoughts", entry)

    def add_action(self, step_id: str, text: str) -> None:
        task_id = self._require_session()
        self._log_entry(task_id, step_id, "action", text)

    def add_observation(self, step_id: str, text: str) -> None:
        task_id = self._require_session()
        self._log_entry(task_id, step_id, "observation", text)

    def add_decision(self, step_id: str, text: str) -> None:
        task_id = self._require_session()
        self._log_entry(task_id, step_id, "decision", text)

    def end_session(self) -> None:
        task_id = self._require_session()
        self._log_entry(task_id, None, "session_end", "Trace session ended.")
        with self._lock:
            self._current_task_id = None

    def get_live_stream(self, task_id: str, tail: int = 200) -> List[Dict[str, Any]]:
        path = self._log_path(task_id)
        if not path.exists():
            return []
        entries: List[Dict[str, Any]] = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return entries[-tail:]

    def _require_session(self) -> str:
        with self._lock:
            if not self._current_task_id:
                raise RuntimeError("No active trace session. Call start_session first.")
            return self._current_task_id

    def _log_path(self, task_id: str) -> Path:
        safe_id = task_id.replace("/", "_")
        return TRACE_LOG_DIR / f"{safe_id}.jsonl"

    def _log_entry(
        self,
        task_id: str,
        step_id: str | None,
        entry_type: str,
        text: str,
    ) -> Dict[str, Any]:
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "task_id": task_id,
            "step_id": step_id,
            "type": entry_type,
            "text": text,
        }
        path = self._log_path(task_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        state_bus.publish("trace", entry)
        return entry


TRACER = ThoughtTracer()


def get_live_stream(task_id: str, tail: int = 200) -> List[Dict[str, Any]]:
    return TRACER.get_live_stream(task_id, tail=tail)


__all__ = ["ThoughtTracer", "TRACER", "get_live_stream"]
