"""Reusable simulation scenarios for regression testing."""

from __future__ import annotations

from typing import List

from core import controller

DEFAULT_SCENARIOS = [
    "simulate organizing a folder structure for a new app",
    "simulate debugging a math function",
]


def run_simulation_scenarios(goals: List[str] | None = None) -> List[str]:
    """Run a batch of goals sequentially under simulation mode."""
    goals = goals or DEFAULT_SCENARIOS
    previous_mode = controller.SIMULATION_MODE
    controller.SIMULATION_MODE = True
    task_ids: List[str] = []
    try:
        for index, goal in enumerate(goals, start=1):
            task_id = f"scenario-{index:02d}"
            controller.handle_goal(goal, task_id=task_id)
            task_ids.append(task_id)
    finally:
        controller.SIMULATION_MODE = previous_mode
    return task_ids


__all__ = ["run_simulation_scenarios", "DEFAULT_SCENARIOS"]
