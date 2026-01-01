"""Prompt decoration utilities that enforce ASTRA policy constraints."""

from __future__ import annotations

from typing import Any, Dict, Iterable, List

from core import policy, runtime_control, vision
from core.personality import load_profile


def decorate_prompt(base: str, context: Dict[str, Any] | None = None) -> str:
    """Wrap model prompts with policy, persona, and constraint context."""
    context = context or {}
    task_id = context.get("task_id")
    constraints = _stringify_list(context.get("constraints", []))
    clarifications = _normalize_clarifications(context.get("clarifications"))
    if task_id and not clarifications:
        clarifications = _normalize_clarifications(
            runtime_control.get_status(task_id).get("clarifications", [])
        )

    greeting = policy.greet_creator()
    address_line = policy.address("I'm preparing a reasoning prompt that honors your guidance.")
    persona = load_profile().summarize_profile()
    vision_text = vision.get_vision()

    sections: List[str] = [
        greeting,
        address_line,
        f"Persona Summary: {persona}",
    ]
    if vision_text:
        sections.append(f"Vision Alignment Target: {vision_text}")
    if constraints:
        sections.append("Operational Constraints:\n- " + "\n- ".join(constraints))
    if clarifications:
        sections.append("Recent Clarifications:\n- " + "\n- ".join(clarifications))
    sections.append("Primary Prompt:\n" + base.strip())
    return "\n\n".join(sections).strip()


def _stringify_list(values: Iterable[Any]) -> List[str]:
    output: List[str] = []
    for value in values or []:
        if isinstance(value, dict):
            output.append("; ".join(f"{k}: {v}" for k, v in value.items()))
        else:
            output.append(str(value))
    return output


def _normalize_clarifications(raw: Any) -> List[str]:
    clarifications: List[str] = []
    for entry in raw or []:
        if isinstance(entry, dict):
            question = entry.get("question")
            answer = entry.get("answer") or entry.get("response") or entry.get("text")
            if question and answer:
                clarifications.append(f"{question} → {answer}")
            elif answer:
                clarifications.append(str(answer))
        else:
            clarifications.append(str(entry))
    return clarifications


__all__ = ["decorate_prompt"]
