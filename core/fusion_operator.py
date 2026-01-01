"""Combine existing skills into new composite capabilities."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Tuple

from core.skills import Skill, get_library
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LAB_DIR = ROOT_DIR / "astra_lab" / "skills_proposed"
LAB_DIR.mkdir(parents=True, exist_ok=True)


def analyze_overlap(skill_a: Skill, skill_b: Skill) -> Tuple[int, int]:
    triggers = set(skill_a.trigger_phrases) & set(skill_b.trigger_phrases)
    tools = set(skill_a.tool_requirements) & set(skill_b.tool_requirements)
    return len(triggers), len(tools)


def merge_skills(skill_a: Skill, skill_b: Skill, new_name: str) -> Skill:
    trigger_phrases = list({*skill_a.trigger_phrases, *skill_b.trigger_phrases})
    steps = skill_a.steps + ["--- fusion breakpoint ---"] + skill_b.steps
    tools = list({*skill_a.tool_requirements, *skill_b.tool_requirements})
    description = f"Fusion of {skill_a.name} and {skill_b.name} workflows."
    return Skill(
        name=new_name,
        description=description,
        trigger_phrases=trigger_phrases,
        steps=steps,
        tool_requirements=tools,
    )


def generate_fused_description(skill: Skill) -> str:
    return (
        f"{skill.name}: {skill.description}\n"
        f"Triggers: {', '.join(skill.trigger_phrases)}\n"
        f"Tools: {', '.join(skill.tool_requirements)}"
    )


def save_to_lab(skill: Skill) -> Path:
    path = LAB_DIR / f"{skill.name}.json"
    path.write_text(json.dumps(skill.to_dict(), indent=2), encoding="utf-8")
    return path


__all__ = ["analyze_overlap", "merge_skills", "generate_fused_description", "save_to_lab"]

