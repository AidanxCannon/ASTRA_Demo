"""ASTRA main loop integrating planning, execution, observation, and memory."""

from __future__ import annotations

import os
import warnings
from datetime import datetime
from pathlib import Path

warnings.filterwarnings("ignore", category=DeprecationWarning)
os.environ.setdefault("QT_LOGGING_RULES", "qt.qpa.*=false")

from core import controller, learning_scheduler
from core.agent.autonomy import run_task as run_autonomy
from data import setup as data_setup

ROOT_DIR = Path(__file__).resolve().parent
MAIN_LOG = ROOT_DIR / "data" / "logs" / "main.log"


def main() -> None:
    """Run the autonomous ASTRA loop."""
    data_setup.ensure_directories()
    learning_scheduler.start_scheduler()
    print("🌌 ASTRA – Artificial Self-Thinking and Reasoning Assistant")
    goal = input("🎯 Enter a high-level goal for ASTRA:\n> ").strip()

    if not goal:
        print("⚠️ No goal supplied. Exiting.")
        return

    _log(f"Goal received: {goal}")
    plan = controller.handle_goal(goal)
    _log(f"Controller completed goal with {len(plan)} steps.")

    print("🤖 Launch autonomous loop? (y/N)")
    if input("> ").strip().lower().startswith("y"):
        auto_plan = run_autonomy(goal, metadata={"invoked_from": "cli"})
        _log(f"Autonomy loop stored at data/autonomy/{auto_plan.task.id}")

    print("🏁 ASTRA completed the controller run.")


def _log(message: str) -> None:
    MAIN_LOG.parent.mkdir(parents=True, exist_ok=True)
    MAIN_LOG.open("a", encoding="utf-8").write(f"[{datetime.utcnow().isoformat()}] {message}\n")


if __name__ == "__main__":
    main()
