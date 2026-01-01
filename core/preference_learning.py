"""Preference learner that adapts ASTRA's personality from feedback."""

from __future__ import annotations

from typing import Optional

from core.personality import PersonalityProfile, load_profile, save_profile

POSITIVE_CUES = ("i like", "love that", "great job", "perfect", "nice")
NEGATIVE_CUES = ("too formal", "too long", "not helpful", "hate", "annoying", "bad")


def track_user_feedback(message: str, rating: Optional[float]) -> PersonalityProfile:
    """Adjust personality traits based on explicit or inferred ratings."""
    profile = load_profile()
    score = rating if rating is not None else _infer_rating(message)

    if score >= 0.7:
        _reinforce(profile, message)
    elif score <= 0.3:
        _attenuate(profile, message)

    save_profile(profile)
    return profile


def _reinforce(profile: PersonalityProfile, message: str) -> None:
    message_lower = message.lower()
    if "concise" in message_lower:
        profile.update_trait("formality", profile.formality - 0.05)
    if "fun" in message_lower or "humor" in message_lower:
        profile.update_trait("humor", profile.humor + 0.05)
    if "empathetic" in message_lower or "supportive" in message_lower:
        profile.update_trait("empathy", profile.empathy + 0.05)
    else:
        profile.update_trait("creativity", profile.creativity + 0.02)


def _attenuate(profile: PersonalityProfile, message: str) -> None:
    lower = message.lower()
    if "too formal" in lower:
        profile.update_trait("formality", profile.formality - 0.1)
    if "too casual" in lower or "unprofessional" in lower:
        profile.update_trait("formality", profile.formality + 0.1)
    if "boring" in lower or "dry" in lower:
        profile.update_trait("creativity", profile.creativity + 0.05)
    if "too long" in lower:
        profile.update_trait("creativity", profile.creativity - 0.03)


def _infer_rating(message: str) -> float:
    lower = message.lower()
    if any(phrase in lower for phrase in POSITIVE_CUES):
        return 0.8
    if any(phrase in lower for phrase in NEGATIVE_CUES):
        return 0.2
    return 0.5


__all__ = ["track_user_feedback"]

