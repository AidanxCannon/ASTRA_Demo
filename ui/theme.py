"""Central theme tokens for ASTRA's UI."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    bg: str = "#0E0E10"
    panel: str = "#17171B"
    panelRaised: str = "#1E1E24"
    text: str = "#ECECF1"
    textDim: str = "#B9BBC6"
    accent: str = "#7C3AED"
    accent2: str = "#9B6BFF"
    border: str = "#2A2A31"
    success: str = "#23C55E"
    warn: str = "#F59E0B"
    danger: str = "#EF4444"
    radius: int = 12
    spacing: int = 12
    fontSize: int = 15
    headingSize: int = 22


THEME = Theme()
