"""Conflict resolution helpers for live plan updates."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from core import audit_logger, planner, runtime_control

ROOT_DIR = Path(__file__).resolve().parents[1]
PLANS_DIR = ROOT_DIR / "data" / "plans"


def detect_conflict(current_step: Dict[str, Any] | None, new_instruction: str | None) -> bool:
    if not current_step or not new_instruction:
        return False
    description = (current_step.get("description") or "").lower()
    override = new_instruction.lower()
    direct_override = any(keyword in override for keyword in ("instead", "cancel", "stop", "pivot"))
    same_target = bool(description and override and any(token in override for token in description.split()))
    return direct_override or (same_target and description not in override)


def propose_resolution(
    current_step: Dict[str, Any] | None,
    new_instruction: str,
    max_steps: int = 3,
) -> Dict[str, Any]:
    """Generate a small plan fragment that merges the new instruction."""
    if not new_instruction:
        return {"summary": "No override provided.", "next_steps": []}
    basis = current_step.get("description", "") if current_step else ""
    merged_goal = (
        "Resolve the following live instruction update without discarding progress.\n"
        f"Current focus: {basis}\n"
        f"New instruction: {new_instruction}\n"
        "Plan the next incremental steps (1-3 items)."
    )
    new_steps = planner.create_plan(merged_goal)[:max_steps]
    summary = f"Integrated override: {new_instruction}"
    return {"summary": summary, "next_steps": new_steps}


def commit_resolution(
    task_id: str,
    plan: List[Dict[str, Any]],
    resolution: Dict[str, Any],
    insert_after: int | None = None,
) -> List[Dict[str, Any]]:
    """Persist resolution updates, log them, and keep the task running."""
    next_steps = resolution.get("next_steps") or []
    inserted_ids: List[str] = []
    insert_pos = len(plan) if insert_after is None else max(0, insert_after + 1)
    for offset, step in enumerate(next_steps, start=1):
        step_id = f"override-{len(plan) + offset}"
        plan.insert(
            insert_pos,
            {
                "id": step_id,
                "description": step if isinstance(step, str) else step.get("description", str(step)),
                "status": "pending",
                "dependencies": [],
            }
        )
        insert_pos += 1
        inserted_ids.append(step_id)
    _persist_plan(task_id, plan)
    audit_logger.append(
        "plan_updated_after_conflict",
        {"task_id": task_id, "inserted_steps": inserted_ids, "summary": resolution.get("summary")},
    )
    if resolution.get("summary"):
        runtime_control.inject_instruction(task_id, resolution["summary"])
    return plan


def _persist_plan(task_id: str, plan: List[Dict[str, Any]]) -> Path:
    PLANS_DIR.mkdir(parents=True, exist_ok=True)
    path = PLANS_DIR / f"{task_id}.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(plan, handle, indent=2)
    return path


__all__ = ["detect_conflict", "propose_resolution", "commit_resolution"]
