"""Self-improvement routines for ASTRA's skill system."""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict

from core import brain
from core.safety_hooks import (
    backup_before_overwrite,
    require_user_approval_for_core_changes,
    verify_safe_code_diff,
)
from core.skill_executor import modify_skill
from core.skills import get_library, Skill

ROOT_DIR = Path(__file__).resolve().parents[1]
SKILL_LOG = ROOT_DIR / "data" / "logs" / "skills.log"
IMPROVEMENT_LOG = ROOT_DIR / "data" / "logs" / "self_improvement.log"
ARCHIVE_DIR = ROOT_DIR / "data" / "skills" / "archive"


def evaluate_skill_performance() -> Dict[str, Dict[str, float]]:
    """Parse skill execution logs to compute success rates."""
    performance: Dict[str, Dict[str, float]] = {}
    if not SKILL_LOG.exists():
        return performance
    with SKILL_LOG.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            skill = entry.get("skill")
            if not skill:
                continue
            stats = performance.setdefault(skill, {"runs": 0, "success": 0})
            stats["runs"] += 1
            if entry.get("success"):
                stats["success"] += 1
    for stats in performance.values():
        if stats["runs"]:
            stats["rate"] = stats["success"] / stats["runs"]
    return performance


def plan_skill_upgrade(skill_name: str) -> str:
    """Ask the model for ideas on improving a particular skill."""
    library = get_library()
    skill = library.get_skill(skill_name)
    if not skill:
        raise ValueError(f"Skill '{skill_name}' not found.")
    prompt = (
        f"Skill '{skill.name}' currently has these steps:\n"
        + "\n".join(f"- {step}" for step in skill.steps)
        + "\nSuggest concrete improvements to make the skill faster or more reliable."
    )
    return brain.think(prompt, task_type="analysis", model="llama3:8b")


def implement_skill_upgrade(skill_name: str, plan_text: str) -> Skill:
    """Modify skill steps after passing safety hooks."""
    require_user_approval_for_core_changes()
    verify_safe_code_diff(plan_text)
    library = get_library()
    skill = library.get_skill(skill_name)
    if not skill:
        raise ValueError(f"Skill '{skill_name}' not found.")
    archive_old_version(skill_name)
    updated = modify_skill(skill_name, plan_text)
    _log_improvement(skill_name, plan_text)
    return updated


def archive_old_version(skill_name: str) -> Path:
    """Backup the current version of a skill prior to modification."""
    library = get_library()
    skill = library.get_skill(skill_name)
    if not skill:
        raise ValueError(f"Skill '{skill_name}' not found.")
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    path = ARCHIVE_DIR / f"{skill_name}_{timestamp}.json"
    path.write_text(json.dumps(skill.to_dict(), indent=2), encoding="utf-8")
    backup_before_overwrite(path)
    return path


def _log_improvement(skill_name: str, plan: str) -> None:
    IMPROVEMENT_LOG.parent.mkdir(parents=True, exist_ok=True)
    entry = {"timestamp": datetime.utcnow().isoformat(), "skill": skill_name, "plan": plan}
    with IMPROVEMENT_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


__all__ = [
    "evaluate_skill_performance",
    "plan_skill_upgrade",
    "implement_skill_upgrade",
    "archive_old_version",
]

