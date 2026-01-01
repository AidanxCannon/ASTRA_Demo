"""Skill storage and retrieval for ASTRA."""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT_DIR / "data" / "skills"
SKILLS_PATH = SKILLS_DIR / "skills.json"
SKILLS_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class Skill:
    name: str
    description: str
    trigger_phrases: List[str]
    steps: List[str]
    tool_requirements: List[str]

    def matches(self, text: str) -> bool:
        lowered = text.lower()
        return any(trigger.lower() in lowered for trigger in self.trigger_phrases)

    def to_dict(self) -> Dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict) -> "Skill":
        return cls(
            name=data["name"],
            description=data.get("description", ""),
            trigger_phrases=list(data.get("trigger_phrases", [])),
            steps=list(data.get("steps", [])),
            tool_requirements=list(data.get("tool_requirements", [])),
        )


class SkillLibrary:
    """In-memory registry of skills persisted to disk."""

    def __init__(self) -> None:
        self._skills: Dict[str, Skill] = {}
        self._load()

    def add_skill(self, skill: Skill) -> None:
        self._skills[skill.name] = skill
        self._save()

    def delete_skill(self, name: str) -> None:
        if name in self._skills:
            del self._skills[name]
            self._save()

    def get_skill(self, name: str) -> Optional[Skill]:
        return self._skills.get(name)

    def find_by_trigger(self, text: str) -> List[Skill]:
        return [skill for skill in self._skills.values() if skill.matches(text)]

    def list_skills(self) -> List[Skill]:
        return list(self._skills.values())

    def export_all(self) -> List[Dict]:
        return [skill.to_dict() for skill in self._skills.values()]

    def _save(self) -> None:
        SKILLS_PATH.parent.mkdir(parents=True, exist_ok=True)
        with SKILLS_PATH.open("w", encoding="utf-8") as handle:
            json.dump(self.export_all(), handle, indent=2)

    def _load(self) -> None:
        if SKILLS_PATH.exists():
            try:
                data = json.loads(SKILLS_PATH.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                data = []
            for entry in data or []:
                skill = Skill.from_dict(entry)
                self._skills[skill.name] = skill


_library: Optional[SkillLibrary] = None


def get_library() -> SkillLibrary:
    global _library
    if _library is None:
        _library = SkillLibrary()
    return _library


__all__ = ["Skill", "SkillLibrary", "get_library"]

