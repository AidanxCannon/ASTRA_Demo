"""Generate structured visual restyle plans from natural language prompts."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from typing import Dict, List

from ui.astra_app_style import THEMES


PALETTE_PRESETS = {
    "neon": {"primary": "#0FF0FC", "secondary": "#FC0FC0", "accent": "#05FFA1", "background": "#050510"},
    "pastel": {"primary": "#A5B4FC", "secondary": "#FBCFE8", "accent": "#FDE68A", "background": "#FFF7ED"},
    "minimal": {"primary": "#111111", "secondary": "#FFFFFF", "accent": "#7C3AED", "background": "#F3F4F6"},
    "forest": {"primary": "#14532D", "secondary": "#22C55E", "accent": "#A3E635", "background": "#041F1A"},
}


@dataclass
class VisualPlan:
    request: str
    palette: Dict[str, str]
    spacing: Dict[str, int]
    components: List[str]
    typography: Dict[str, str]
    notes: str = ""
    theme_name: str = "custom"

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


class UIChangePlanner:
    def __init__(self) -> None:
        self.base_theme = THEMES.get("dark", "")

    def propose(self, request: str) -> VisualPlan:
        normalized = request.lower()
        palette = self._derive_palette(normalized)
        spacing = self._derive_spacing(normalized)
        components = self._suggest_components(normalized)
        typography = self._derive_typography(normalized)
        notes = "Incorporate elevated panels with smooth 300ms transitions."
        if "glass" in normalized or "frosted" in normalized:
            notes = "Use frosted glass blur backgrounds with subtle drop shadows."
        theme_name = re.sub(r"[^a-z0-9]+", "-", request.strip().lower())[:32] or "custom"
        return VisualPlan(
            request=request.strip(),
            palette=palette,
            spacing=spacing,
            components=components,
            typography=typography,
            notes=notes,
            theme_name=theme_name,
        )

    def _derive_palette(self, normalized: str) -> Dict[str, str]:
        for keyword, palette in PALETTE_PRESETS.items():
            if keyword in normalized:
                return palette
        if "light" in normalized:
            return PALETTE_PRESETS["minimal"]
        if "dark" in normalized:
            return {"primary": "#111827", "secondary": "#1F2937", "accent": "#7C3AED", "background": "#050505"}
        if "retro" in normalized:
            return {"primary": "#F97316", "secondary": "#10B981", "accent": "#3B82F6", "background": "#0F172A"}
        return {"primary": "#1C1C1F", "secondary": "#2A2A2E", "accent": "#7C3AED", "background": "#0E0E10"}

    def _derive_spacing(self, normalized: str) -> Dict[str, int]:
        base = 12
        if "compact" in normalized or "density" in normalized:
            base = 8
        elif "airy" in normalized or "spacious" in normalized:
            base = 16
        return {"padding": base, "gap": max(base - 2, 6), "radius": int(base * 1.2)}

    def _suggest_components(self, normalized: str) -> List[str]:
        components = ["sidebar", "chat_window", "timeline"]
        if "cards" in normalized or "dashboard" in normalized:
            components.append("stat_cards")
        if "tabs" in normalized:
            components.append("tab_bar")
        if "glass" in normalized:
            components.append("glass_panels")
        return components

    def _derive_typography(self, normalized: str) -> Dict[str, str]:
        if "serif" in normalized:
            return {"font_family": "Playfair Display", "weight": "500"}
        if "mono" in normalized:
            return {"font_family": "JetBrains Mono", "weight": "400"}
        if "rounded" in normalized:
            return {"font_family": "Nunito", "weight": "600"}
        return {"font_family": "Inter", "weight": "500"}


PLANNER = UIChangePlanner()


def generate_plan_worker(task_id: str, prompt: str, *, task_type: str = "ui_plan"):
    plan = PLANNER.propose(prompt)
    return {"task_id": task_id, "plan": asdict(plan)}


__all__ = ["UIChangePlanner", "PLANNER", "generate_plan_worker", "VisualPlan"]
