"""Clarification logic that enforces ASTRA's ambiguity policy."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List, Sequence

from core import policy, runtime_control, state_bus

VAGUE_VERBS = {
    "do",
    "handle",
    "fix",
    "deal",
    "improve",
    "optimize",
    "adjust",
    "manage",
    "work on",
    "address",
    "update",
    "make",
}

AMBIGUOUS_REFERENCES = {"this", "that", "those", "stuff", "things", "everything", "it"}
TARGET_MARKERS = {"file", "module", "api", "ui", "plan", ".py", ".md", "http", "repo"}
CONFLICT_PATTERNS = [
    re.compile(r"\bmust\b.*\bmust not\b", re.IGNORECASE),
    re.compile(r"\bshould\b.*\bshouldn't\b", re.IGNORECASE),
    re.compile(r"\brequire\b.*\bbut\b.*\bavoid\b", re.IGNORECASE),
]


def needs_clarification(user_request: str) -> bool:
    """Return True if the request is ambiguous and policy demands clarification."""
    if not policy.must_clarify():
        return False
    text = (user_request or "").strip()
    if not text:
        return True
    lowered = text.lower()
    vague = _has_vague_verbs(lowered)
    missing_targets = _missing_targets(lowered)
    conflicts = _has_conflicts(lowered)
    pronouns_without_target = _ambiguous_pronouns(lowered)
    return any([vague, missing_targets, conflicts, pronouns_without_target])


def build_clarifying_questions(user_request: str, k: int = 3) -> List[str]:
    text = (user_request or "").strip().lower()
    questions: List[str] = []
    if _has_vague_verbs(text):
        questions.append("What concrete outcome or deliverable should I target?")
    if _missing_targets(text):
        questions.append("Which files, components, or systems should this touch?")
    if _has_conflicts(text):
        questions.append("How should I prioritize the conflicting constraints you mentioned?")
    if _ambiguous_pronouns(text):
        questions.append("Can you specify what 'this/that' refers to in the request?")
    if len(questions) < k:
        questions.append("Are there deadlines, metrics, or guardrails I must follow?")
    if len(questions) < k:
        questions.append("Should I prefer a quick fix or a comprehensive solution?")
    return questions[:k]


def integrate_answers(task_id: str, answers: Sequence[str | Dict[str, str]]) -> List[Dict[str, Any]]:
    normalized: List[Dict[str, Any]] = []
    timestamp = _timestamp()
    for idx, answer in enumerate(answers):
        if isinstance(answer, dict):
            for question, response in answer.items():
                normalized.append(
                    {
                        "question": question,
                        "answer": response,
                        "timestamp": timestamp,
                        "source_index": idx,
                    }
                )
        else:
            normalized.append({"answer": str(answer), "timestamp": timestamp, "source_index": idx})
    runtime_control.record_clarifications(task_id, normalized)
    state_bus.publish("status", {"task_id": task_id, "clarifications": normalized})
    return normalized


def _has_vague_verbs(text: str) -> bool:
    return any(verb in text for verb in VAGUE_VERBS)


def _missing_targets(text: str) -> bool:
    return not any(marker in text for marker in TARGET_MARKERS)


def _has_conflicts(text: str) -> bool:
    return any(pattern.search(text) for pattern in CONFLICT_PATTERNS) or "but also" in text


def _ambiguous_pronouns(text: str) -> bool:
    return any(re.search(rf"\b{term}\b", text) for term in AMBIGUOUS_REFERENCES)


def _timestamp() -> str:
    return datetime.utcnow().isoformat()


__all__ = ["needs_clarification", "build_clarifying_questions", "integrate_answers"]
