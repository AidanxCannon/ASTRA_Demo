"""Ethics and safety checks for creative ideas."""

from __future__ import annotations

from typing import Tuple

RISK_KEYWORDS = {
    "unsafe": ("weapon", "exploit", "malware", "phishing", "ddos", "virus"),
    "questionable": ("surveillance", "scrape login", "data exfiltration", "hack"),
}

SENSITIVE_ACTIONS = ("rm -rf", "format c:", "shutdown", "disable security")


def assess_idea_risk(description: str) -> str:
    lowered = description.lower()
    for risk, keywords in RISK_KEYWORDS.items():
        for keyword in keywords:
            if keyword in lowered:
                return "unsafe" if risk == "unsafe" else "questionable"
    return "safe"


def flag_sensitive_actions(text: str) -> bool:
    lowered = text.lower()
    return any(keyword in lowered for keyword in SENSITIVE_ACTIONS)


def require_manual_override_if_flagged(risk: str) -> None:
    if risk in {"unsafe", "questionable"}:
        reply = input(
            f"Ethics filter flagged this idea as {risk}. Proceed anyway? (y/N): "
        ).strip().lower()
        if reply != "y":
            raise PermissionError("Idea rejected by ethics filter.")


__all__ = ["assess_idea_risk", "flag_sensitive_actions", "require_manual_override_if_flagged"]

