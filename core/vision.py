"""Long-term vision alignment helpers."""

from __future__ import annotations

from difflib import SequenceMatcher
from pathlib import Path

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
VISION_PATH = ROOT_DIR / "data" / "vision.txt"


def set_vision(text: str) -> None:
    VISION_PATH.parent.mkdir(parents=True, exist_ok=True)
    VISION_PATH.write_text(text.strip(), encoding="utf-8")


def get_vision() -> str:
    if not VISION_PATH.exists():
        return ""
    return VISION_PATH.read_text(encoding="utf-8").strip()


def align_action_with_vision(action_description: str) -> float:
    """Return similarity between action and stored vision (0-1)."""
    vision = get_vision()
    if not vision:
        return 1.0
    return SequenceMatcher(None, action_description.lower(), vision.lower()).ratio()


def advise_if_off_course(action_description: str, threshold: float = 0.4) -> bool:
    """Return True if the action diverges from the long-term vision."""
    similarity = align_action_with_vision(action_description)
    return similarity < threshold


__all__ = ["set_vision", "get_vision", "align_action_with_vision", "advise_if_off_course"]

