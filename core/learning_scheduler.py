"""Scheduler that keeps ASTRA's adaptive systems fresh."""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime
from pathlib import Path

from core import adaptive_memory, self_reflection
from core import continuous_learning
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
SCHEDULE_PATH = ROOT_DIR / "data" / "config" / "learning_schedule.json"

JOBS = {
    "six_hour_summary": {"interval": 6 * 3600, "handler": "_run_interaction_summary"},
    "nightly_reflection": {"interval": 24 * 3600, "handler": "_run_nightly_reflection"},
    "weekly_decay": {"interval": 7 * 24 * 3600, "handler": "_run_decay"},
    "daily_skill_review": {"interval": 24 * 3600, "handler": "_run_continuous_learning"},
}

_thread: threading.Thread | None = None
_stop_flag = False


def start_scheduler() -> None:
    global _thread
    if _thread and _thread.is_alive():
        return
    _thread = threading.Thread(target=_loop, daemon=True)
    _thread.start()


def stop_scheduler() -> None:
    global _stop_flag
    _stop_flag = True


def _loop() -> None:
    while not _stop_flag:
        schedule = _load_schedule()
        now = time.time()
        for job_name, job in JOBS.items():
            last_run = schedule.get(job_name, 0)
            if now - last_run >= job["interval"]:
                _execute_job(job_name, job)
                schedule[job_name] = now
                _save_schedule(schedule)
        time.sleep(60)


def _execute_job(name: str, job: dict) -> None:
    handler_name = job["handler"]
    globals()[handler_name]()  # call the respective handler


def _run_interaction_summary() -> None:
    interactions = adaptive_memory.recent_interactions(limit=50)
    if interactions:
        adaptive_memory.summarize_interaction(interactions)


def _run_nightly_reflection() -> None:
    self_reflection.nightly_reflection()


def _run_decay() -> None:
    adaptive_memory.decay_memory()


def _run_continuous_learning() -> None:
    continuous_learning.run_daily_review()


def _load_schedule() -> dict:
    if SCHEDULE_PATH.exists():
        try:
            return json.loads(SCHEDULE_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {name: 0 for name in JOBS}


def _save_schedule(schedule: dict) -> None:
    SCHEDULE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SCHEDULE_PATH.write_text(json.dumps(schedule, indent=2), encoding="utf-8")


__all__ = ["start_scheduler", "stop_scheduler"]
