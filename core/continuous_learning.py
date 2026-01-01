"""Continuous learning loop for generating new skills."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

from core.skill_trainer import record_new_skill
from core.skill_recommender import recommend_skills
from core.skills import Skill

ROOT_DIR = Path(__file__).resolve().parents[1]
ACTION_LOG = ROOT_DIR / "data" / "logs" / "actions.log"


def run_daily_review() -> List[Skill]:
    """Review recent actions and propose new skills."""
    sessions = _gather_recent_sessions(hours=24)
    trained_skills = []
    for session in sessions:
        print(f"Found candidate session: {session[:80]}...")
        try:
            recommendations = recommend_skills(session)
        except Exception:
            recommendations = []
        if recommendations and recommendations[0]["score"] > 0.85:
            continue  # Already covered
        approve = input("Convert this workflow into a skill? (y/N): ").strip().lower()
        if approve == "y":
            log = [
                {"role": "user", "message": session},
                {"role": "assistant", "message": session},
            ]
            skill = record_new_skill(log)
            if skill:
                trained_skills.append(skill)
    return trained_skills


def _gather_recent_sessions(hours: int) -> List[str]:
    if not ACTION_LOG.exists():
        return []
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    sessions = []
    with ACTION_LOG.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            timestamp = entry.get("timestamp")
            if not timestamp:
                continue
            if datetime.fromisoformat(timestamp) >= cutoff:
                sessions.append(entry.get("command", ""))
    return sessions


__all__ = ["run_daily_review"]
