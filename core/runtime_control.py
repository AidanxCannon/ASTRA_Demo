"""Runtime control primitives that allow live oversight of ASTRA."""

from __future__ import annotations

import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Any, Callable, Dict, List

from data import setup as data_setup

from core import audit_logger, state_bus

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
RUNTIME_DIR = ROOT_DIR / "data" / "runtime"
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

StateDict = Dict[str, Any]

_lock = Lock()


def pause(task_id: str) -> StateDict:
    state = _update_state(task_id, lambda s: s.update({"state": "paused", "pause_requested": True}))
    audit_logger.log_pause({"task_id": task_id})
    return state


def resume(task_id: str) -> StateDict:
    def _resume(state: StateDict) -> None:
        state["state"] = "running"
        state["pause_requested"] = False

    state = _update_state(task_id, _resume)
    audit_logger.log_resume({"task_id": task_id})
    return state


def inject_instruction(task_id: str, text: str) -> Dict[str, Any]:
    instruction = {"text": text, "timestamp": _timestamp()}

    def _inject(state: StateDict) -> None:
        state.setdefault("instructions", []).append(instruction)
        state["pending_instruction"] = instruction

    state = _update_state(task_id, _inject)
    audit_logger.log_update_instruction({"task_id": task_id, "instruction": instruction})
    return {"state": state, "instruction": instruction}


def replace_goal(task_id: str, new_goal: str) -> StateDict:
    state = _update_state(task_id, lambda s: s.update({"goal": new_goal}))
    audit_logger.log_manual_override({"task_id": task_id, "new_goal": new_goal})
    return state


def pop_instruction(task_id: str) -> Dict[str, Any] | None:
    with _lock:
        path = _state_path(task_id)
        state = _load_state(task_id)
        queue = state.get("instructions", [])
        if not queue:
            return None
        instruction = queue.pop(0)
        state["last_instruction_consumed"] = instruction
        state["last_updated"] = _timestamp()
        _save_state(path, state)
    state_bus.publish("status", state)
    return instruction


def rollback_step(task_id: str, n: int = 1) -> Dict[str, Any]:
    result: Dict[str, Any] = {"task_id": task_id, "steps": n, "status": "skipped"}
    git = shutil.which("git")
    if git:
        try:
            subprocess.run([git, "-C", str(ROOT_DIR), "rev-parse", "--is-inside-work-tree"], check=True, capture_output=True)
            subprocess.run([git, "-C", str(ROOT_DIR), "reset", "--hard", f"HEAD~{n}"], check=True, capture_output=True)
            result["status"] = "success"
        except subprocess.CalledProcessError as exc:
            result["status"] = "error"
            result["detail"] = exc.stderr.decode("utf-8", errors="ignore") if exc.stderr else str(exc)
    else:
        result["status"] = "git_unavailable"
    state = _update_state(task_id, lambda s: s.update({"last_rollback": result}))
    audit_logger.log_rollback(result)
    return {"state": state, "result": result}


def inject_instruction_queue(task_id: str, instructions: List[str]) -> StateDict:
    def _bulk(state: StateDict) -> None:
        state.setdefault("instructions", []).extend(
            {"text": text, "timestamp": _timestamp()} for text in instructions
        )

    state = _update_state(task_id, _bulk)
    audit_logger.log_update_instruction({"task_id": task_id, "batch": instructions})
    return state


def record_clarifications(task_id: str, clarifications: List[Dict[str, Any]]) -> StateDict:
    def _record(state: StateDict) -> None:
        bucket = state.setdefault("clarifications", [])
        bucket.extend(clarifications)

    state = _update_state(task_id, _record)
    audit_logger.append(
        "clarification_recorded", {"task_id": task_id, "count": len(clarifications)}
    )
    return state


def get_status(task_id: str) -> StateDict:
    with _lock:
        state = _load_state(task_id)
    return {
        "state": state.get("state", "running"),
        "current_step": state.get("current_step"),
        "progress": state.get("progress"),
        "goal": state.get("goal"),
        "instructions": state.get("instructions", []),
        "clarifications": state.get("clarifications", []),
        "pause_requested": state.get("pause_requested", False),
        "last_updated": state.get("last_updated"),
    }


def update_progress(task_id: str, current_step: str | None, progress: Dict[str, Any]) -> StateDict:
    def _update(state: StateDict) -> None:
        state["current_step"] = current_step
        state["progress"] = progress

    return _update_state(task_id, _update)


def _state_path(task_id: str) -> Path:
    safe_id = (task_id or "default").replace("/", "_")
    return RUNTIME_DIR / f"{safe_id}.json"


def _load_state(task_id: str) -> StateDict:
    path = _state_path(task_id)
    if not path.exists():
        return _default_state(task_id)
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (json.JSONDecodeError, OSError):
        data = _default_state(task_id)
    return data


def _save_state(path: Path, state: StateDict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, ensure_ascii=False)


def _update_state(task_id: str, mutator: Callable[[StateDict], None]) -> StateDict:
    with _lock:
        path = _state_path(task_id)
        state = _load_state(task_id)
        mutator(state)
        state["last_updated"] = _timestamp()
        _save_state(path, state)
    state_bus.publish("status", state)
    return state


def _default_state(task_id: str) -> StateDict:
    return {
        "task_id": task_id,
        "state": "running",
        "current_step": None,
        "progress": {"completed": 0, "total": 0, "percent": 0.0},
        "goal": None,
        "instructions": [],
        "clarifications": [],
        "pause_requested": False,
        "last_updated": _timestamp(),
    }


def _timestamp() -> str:
    return datetime.utcnow().isoformat()


__all__ = [
    "pause",
    "resume",
    "inject_instruction",
    "inject_instruction_queue",
    "replace_goal",
    "pop_instruction",
    "rollback_step",
    "record_clarifications",
    "get_status",
    "update_progress",
]
