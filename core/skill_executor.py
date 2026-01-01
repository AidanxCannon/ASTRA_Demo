"""Execution engine for reusable ASTRA skills."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from core import actions, brain
from core.skills import get_library, Skill

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT_DIR / "data" / "logs" / "skills.log"


def run_skill(name: str, **params: Any) -> Dict[str, Any]:
    """Execute each step of a stored skill."""
    library = get_library()
    skill = library.get_skill(name)
    if not skill:
        raise ValueError(f"Skill '{name}' not found.")

    results = []
    for step in skill.steps:
        formatted_step = step.format(**params) if params else step
        outcome = actions.run_action(formatted_step)
        results.append({"step": formatted_step, "outcome": outcome})
        if not outcome["result"].get("success", True):
            break

    summary_prompt = (
        f"Skill '{skill.name}' executed with the following outcomes:\n"
        + "\n".join(f"- {item['step']}: {item['outcome']['summary']}" for item in results)
        + "\nProvide a short success/failure summary."
    )
    summary = brain.think(summary_prompt, task_type="analysis", model="phi3:3.8b")
    success = all(item["outcome"]["result"].get("success", True) for item in results)
    _log_execution(skill, results, summary, success)
    return {"skill": skill.name, "results": results, "summary": summary, "success": success}


def modify_skill(name: str, feedback: str) -> Skill:
    """Use the model to refine skill steps in response to feedback."""
    library = get_library()
    skill = library.get_skill(name)
    if not skill:
        raise ValueError(f"Skill '{name}' not found.")
    prompt = (
        f"Skill '{skill.name}' currently has these steps:\n"
        + "\n".join(f"- {step}" for step in skill.steps)
        + f"\nFeedback: {feedback}\nPlease rewrite the steps to address the feedback."
    )
    response = brain.think(prompt, task_type="planning", model="llama3:8b")
    new_steps = [line.strip("- ").strip() for line in response.splitlines() if line.strip()]
    if new_steps:
        skill.steps = new_steps
        library.add_skill(skill)
    return skill


def _log_execution(skill: Skill, results: list, summary: str, success: bool) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "skill": skill.name,
        "success": success,
        "summary": summary,
        "results": results,
    }
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


__all__ = ["run_skill", "modify_skill"]

