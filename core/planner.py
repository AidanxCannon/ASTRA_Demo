"""Planning utilities that transform goals into executable subtasks."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from core import brain
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
PLANS_DIR = DATA_DIR / "plans"
PLANS_DIR.mkdir(parents=True, exist_ok=True)


def create_plan(goal: str, metadata: Optional[Dict[str, object]] = None) -> List[Dict]:
    """Break a user goal into ordered subtasks using the brain module."""
    planner_prompt = (
        "You are ASTRA's planner. Break the following goal into 3-6 short, "
        "ordered subtasks. Respond as a numbered list where each line is "
        "Action: <description>."
    )
    if metadata:
        if "budget" in metadata:
            planner_prompt += f"\nBudget: ${metadata['budget']}"
        if "step_limit" in metadata:
            planner_prompt += f"\nStep limit: {metadata['step_limit']}"
    planner_prompt += f"\nGoal: {goal}\nPlan:"
    response = brain.think(planner_prompt, task_type="planning")
    steps = _parse_plan_response(response)
    if not steps:
        steps = [goal.strip()]

    plan = []
    previous_id: str | None = None
    for index, description in enumerate(steps, start=1):
        step_id = f"step-{index}"
        dependencies = [previous_id] if previous_id else []
        plan.append(
            {
                "id": step_id,
                "description": description,
                "status": "pending",
                "dependencies": dependencies,
            }
        )
        previous_id = step_id
    return plan


def save_plan(plan: List[Dict], name: str | None = None) -> Path:
    """Persist a plan to the data/plans directory."""
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = name or f"plan_{timestamp}.json"
    path = PLANS_DIR / filename
    with path.open("w", encoding="utf-8") as handle:
        json.dump(plan, handle, indent=2)
    return path


def load_plan(name: str) -> List[Dict]:
    """Load a previously saved plan by filename."""
    path = PLANS_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"No plan found at {path}")
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _parse_plan_response(response: str) -> List[str]:
    lines = []
    for raw_line in response.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = re.match(r"^[\d\-\.\)]*\s*(.*)", line)
        if match:
            cleaned = match.group(1)
            if cleaned.lower().startswith("action:"):
                cleaned = cleaned.split(":", 1)[1].strip()
            lines.append(cleaned)
    return lines


__all__ = ["create_plan", "save_plan", "load_plan"]
