"""Lightweight mood simulation for ASTRA."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Mood:
    focus: float = 0.6
    confidence: float = 0.6
    curiosity: float = 0.7

    def clamp(self) -> None:
        self.focus = max(0.0, min(1.0, self.focus))
        self.confidence = max(0.0, min(1.0, self.confidence))
        self.curiosity = max(0.0, min(1.0, self.curiosity))

    def label(self) -> str:
        if self.confidence > 0.75 and self.focus > 0.7:
            return "focused"
        if self.curiosity > 0.75:
            return "curious"
        if self.confidence < 0.4:
            return "cautious"
        return "steady"


_mood = Mood()


def update_mood(outcome: str) -> None:
    if outcome == "success":
        _mood.confidence += 0.05
        _mood.focus += 0.02
    elif outcome == "retry":
        _mood.focus -= 0.03
        _mood.curiosity += 0.04
    elif outcome == "fail":
        _mood.confidence -= 0.07
        _mood.focus -= 0.05
    else:
        _mood.curiosity += 0.01
    _mood.clamp()


def current_mood() -> str:
    return _mood.label()


__all__ = ["update_mood", "current_mood"]

