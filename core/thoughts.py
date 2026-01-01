"""Reasoning trace generation for ASTRA responses."""

from __future__ import annotations

import os
import sys

from core import adaptive_memory, brain, context_manager
from core.personality import load_profile
from ui import astra_db


def _env_flag(name: str, default: bool = True) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() not in {"0", "false", "no", "off"}


REASONING_ENABLED = _env_flag("ASTRA_REASONING", True)
REASONING_MODEL = os.getenv("REASONING_MODEL") or None


def _iter_reasoning_models() -> list[str]:
    """Return preferred reasoning models with sensible fallbacks."""
    candidates: list[str] = []
    if REASONING_MODEL:
        candidates.append(REASONING_MODEL)
    if brain.DEFAULT_MODEL not in candidates:
        candidates.append(brain.DEFAULT_MODEL)
    return candidates


def _generate_reasoning(prompt: str, reply: str, personality, context) -> str:
    """Try each reasoning model until one succeeds, otherwise return a placeholder."""
    reasoning_prompt = (
        "You just produced the following reply for ASTRA's user. "
        "Explain your reasoning for this response in 2-3 concise sentences."
        f"\nUser Prompt:\n{prompt}\n\nASTRA Reply:\n{reply}\n\nReasoning:"
    )

    last_error: Exception | None = None
    for model_name in _iter_reasoning_models():
        try:
            return brain.think(
                reasoning_prompt,
                task_type="analysis",
                model=model_name,
                personality=personality,
                context=context,
            ).strip()
        except Exception as exc:  # pragma: no cover - defensive
            last_error = exc
            print(
                f"[ASTRA] Reasoning model '{model_name}' failed: {exc}",
                file=sys.stderr,
            )

    fallback = "Reasoning unavailable."
    if last_error:
        fallback += " (see console for error details)"
    return fallback


def generate_response_with_thoughts(prompt: str, task_type: str = "general") -> tuple[str, str]:
    """
    Call the primary model for a response and capture a reasoning trace.

    Returns:
        tuple[str, str]: (assistant_reply, reasoning_trace)
    """
    personality = load_profile()
    context = context_manager.build_context(prompt)
    reply = brain.think(prompt, task_type=task_type, personality=personality, context=context)

    reasoning = ""
    if REASONING_ENABLED:
        reasoning = _generate_reasoning(prompt, reply, personality, context)
        if reasoning.strip():
            astra_db.add_thought(reasoning)
    try:
        adaptive_memory.store_interaction(prompt, reply, ["chat"])
    except Exception:
        pass
    return reply, reasoning


__all__ = ["generate_response_with_thoughts"]
