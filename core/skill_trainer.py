"""Capture and generalize new skills from successful sessions."""

from __future__ import annotations

import re
from typing import List, Optional

from core import brain
from core.skills import Skill, get_library


def record_new_skill(conversation_log: List[dict]) -> Optional[Skill]:
    """Parse a conversation log into a reusable Skill."""
    if not conversation_log:
        return None
    goal = next((entry["message"] for entry in conversation_log if entry.get("role") == "user"), "")
    if not goal:
        goal = conversation_log[0].get("message", "Untitled Skill")
    steps = _extract_steps(conversation_log)
    if not steps:
        return None
    name = _generate_name(goal)
    description = f"Workflow derived from goal: {goal[:120]}"
    skill = Skill(
        name=name,
        description=description,
        trigger_phrases=[goal[:80]],
        steps=steps,
        tool_requirements=[],
    )
    generalized = generalize_skill(skill)
    save_skill(generalized)
    return generalized


def generalize_skill(skill: Skill) -> Skill:
    """Use the language model to abstract the skill steps."""
    prompt = (
        "You are ASTRA's skill abstraction engine. Rewrite the following steps so they use variables "
        "and placeholders instead of concrete file names. Keep each step on its own line."
        f"\nSkill name: {skill.name}\nDescription: {skill.description}\nSteps:\n"
        + "\n".join(skill.steps)
    )
    response = brain.think(prompt, task_type="planning", model="llama3:8b")
    normalized_steps = [line.strip("- ").strip() for line in response.splitlines() if line.strip()]
    if normalized_steps:
        skill.steps = normalized_steps
    return skill


def save_skill(skill: Skill) -> None:
    library = get_library()
    library.add_skill(skill)


def _extract_steps(conversation_log: List[dict]) -> List[str]:
    steps = []
    for entry in conversation_log:
        if entry.get("role") == "assistant":
            text = entry.get("message", "")
            for line in text.splitlines():
                cleaned = line.strip()
                if re.match(r"^\d+[\).\s-]+", cleaned) or cleaned.startswith("- "):
                    steps.append(re.sub(r"^\d+[\).\s-]+", "", cleaned).strip())
    if not steps:
        steps = [entry.get("message", "") for entry in conversation_log if entry.get("role") == "assistant"]
    return [step for step in steps if step]


def _generate_name(goal: str) -> str:
    base = re.sub(r"[^a-zA-Z0-9]+", "_", goal.lower()).strip("_")
    return base[:40] or "skill_" + str(abs(hash(goal)) % 9999)


__all__ = ["record_new_skill", "generalize_skill", "save_skill"]

