"""Higher-level creative routines for ASTRA."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict

from core import brain, vision
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT_DIR / "data" / "logs" / "creative_sessions.log"


def brainstorm(goal: str) -> List[str]:
    prompt = (
        "Generate five creative concept directions for the following goal. "
        "Keep each concept to one sentence.\nGoal: " + goal
    )
    response = brain.think(prompt, task_type="analysis", model="llama3:8b")
    concepts = [line.strip("- ").strip() for line in response.splitlines() if line.strip()]
    return concepts[:5]


def evaluate_concepts(concepts: List[str]) -> List[Dict[str, float]]:
    scored = []
    user_vision = vision.get_vision()
    for concept in concepts:
        prompt = (
            "Evaluate the following concept for novelty (0-1), feasibility (0-1), and alignment (0-1) "
            f"with the user's vision ({user_vision or 'not specified'}).\nConcept: {concept}\n"
            "Respond as JSON with keys novelty, feasibility, alignment."
        )
        response = brain.think(prompt, task_type="analysis", model="llama3:8b")
        try:
            data = json.loads(response)
        except json.JSONDecodeError:
            data = {"novelty": 0.5, "feasibility": 0.5, "alignment": 0.5}
        scored.append({"concept": concept, **data})
    return scored


def select_best_concept(scored_concepts: List[Dict[str, float]]) -> str:
    if not scored_concepts:
        return ""
    best = max(scored_concepts, key=lambda item: item.get("alignment", 0) + item.get("feasibility", 0))
    return best["concept"]


def log_session(goal: str, concepts: List[str], scored: List[Dict[str, float]], chosen: str) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "goal": goal,
        "concepts": concepts,
        "scored": scored,
        "selected": chosen,
    }
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


__all__ = ["brainstorm", "evaluate_concepts", "select_best_concept", "log_session"]

