"""Nightly self-reflection routines."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import List

from core import adaptive_memory, brain
from core.personality import load_profile, save_profile

ROOT_DIR = Path(__file__).resolve().parents[1]
REFLECTION_LOG = ROOT_DIR / "data" / "logs" / "reflections.log"


def nightly_reflection(sample_size: int = 20) -> str:
    """Summarize recent interactions and update personality traits."""
    entries = _recent_memories(sample_size)
    if not entries:
        return ""

    body = "\n".join(f"- {entry['summary']}" for entry in entries)
    prompt = (
        "Review the following ASTRA interactions. Summarize:\n"
        "1. What ASTRA learned about the user.\n"
        "2. How ASTRA should improve tone or reasoning.\n"
        f"Interactions:\n{body}"
    )
    reflection = brain.think(prompt, task_type="analysis", model="llama3:8b")
    _append_log(reflection)
    _apply_personality_adjustments(reflection)
    return reflection


def _recent_memories(limit: int) -> List[dict]:
    try:
        return adaptive_memory.recent_interactions(limit)
    except Exception:
        return []


def _append_log(text: str) -> None:
    REFLECTION_LOG.parent.mkdir(parents=True, exist_ok=True)
    entry = {"timestamp": datetime.utcnow().isoformat(), "reflection": text}
    with REFLECTION_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _apply_personality_adjustments(reflection: str) -> None:
    profile = load_profile()
    lower = reflection.lower()
    if "more concise" in lower or "too verbose" in lower:
        profile.update_trait("creativity", profile.creativity - 0.03)
        profile.update_trait("formality", profile.formality - 0.02)
    if "warmer tone" in lower or "more empathy" in lower:
        profile.update_trait("empathy", profile.empathy + 0.05)
    if "more professional" in lower or "too casual" in lower:
        profile.update_trait("formality", profile.formality + 0.05)
    save_profile(profile)


__all__ = ["nightly_reflection"]
