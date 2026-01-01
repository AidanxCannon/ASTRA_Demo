"""Persistent personality profile for ASTRA."""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any, Dict

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT_DIR / "data" / "personality.json"


def _clamp(value: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    return max(minimum, min(maximum, value))


@dataclass
class PersonalityProfile:
    name: str = "ASTRA"
    tone: str = "supportive"
    creativity: float = 0.7
    formality: float = 0.4
    humor: float = 0.3
    empathy: float = 0.8
    coding_style: str = "clean & commented"
    vision_statement: str = ""
    _extra: Dict[str, Any] = field(default_factory=dict, repr=False)

    def update_trait(self, trait: str, value: float | str) -> None:
        """Adjust a trait while keeping bounded floats within 0-1."""
        if not hasattr(self, trait):
            raise AttributeError(f"Personality trait '{trait}' does not exist.")
        current = getattr(self, trait)
        if isinstance(current, float) and isinstance(value, (int, float)):
            setattr(self, trait, _clamp(float(value)))
        else:
            setattr(self, trait, value)

    def summarize_profile(self) -> str:
        """Return a natural-language summary of ASTRA's persona."""
        return (
            f"{self.name} speaks in a {self.tone} tone with creativity {self.creativity:.2f}, "
            f"formality {self.formality:.2f}, humor {self.humor:.2f}, and empathy {self.empathy:.2f}. "
            f"Coding style preference: {self.coding_style}. "
            f"Vision: {self.vision_statement or 'not specified'}."
        )

    def export_json(self, path: Path | None = None) -> None:
        target = path or PROFILE_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        data = asdict(self)
        target.write_text(json.dumps(data, indent=2), encoding="utf-8")

    @classmethod
    def import_json(cls, path: Path | None = None) -> "PersonalityProfile":
        target = path or PROFILE_PATH
        if not target.exists():
            profile = cls()
            profile.export_json(target)
            return profile
        data = json.loads(target.read_text(encoding="utf-8"))
        return cls(**data)


def load_profile() -> PersonalityProfile:
    return PersonalityProfile.import_json()


def save_profile(profile: PersonalityProfile) -> None:
    profile.export_json()


__all__ = ["PersonalityProfile", "load_profile", "save_profile"]

