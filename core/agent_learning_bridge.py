"""Bridge for agents to share lessons with ASTRA's memory systems."""

from __future__ import annotations

from typing import List, Dict

from core import adaptive_memory
from core.skill_trainer import generalize_skill, save_skill
from core.skills import Skill

PENDING_EXPERIENCES: List[Dict[str, str]] = []


def submit_experience(agent_id: str, summary: str) -> None:
    PENDING_EXPERIENCES.append({"agent": agent_id, "summary": summary})


def merge_into_adaptive_memory() -> None:
    for item in PENDING_EXPERIENCES:
        adaptive_memory.store_interaction(
            f"Agent {item['agent']} experience",
            item["summary"],
            ["agent"],
        )
    PENDING_EXPERIENCES.clear()


def update_skill_library_from_agents(skills: List[Skill]) -> None:
    for skill in skills:
        generalized = generalize_skill(skill)
        save_skill(generalized)


__all__ = ["submit_experience", "merge_into_adaptive_memory", "update_skill_library_from_agents"]

