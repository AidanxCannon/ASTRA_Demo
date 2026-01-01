"""Vision agent enabling ASTRA to inspect the desktop."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Dict

from core import brain
from data import setup as data_setup

data_setup.ensure_directories()

try:  # pragma: no cover
    import pyautogui
    import pytesseract
    from PIL import Image
except ImportError:  # pragma: no cover
    pyautogui = None
    pytesseract = None
    Image = None  # type: ignore

ROOT_DIR = Path(__file__).resolve().parents[1]
SCREEN_DIR = ROOT_DIR / "data" / "screenshots"
LOG_PATH = ROOT_DIR / "data" / "logs" / "vision.log"
SCREEN_DIR.mkdir(parents=True, exist_ok=True)


def capture_screen() -> Dict[str, str]:
    """Capture the full screen."""
    _require(pyautogui, "pyautogui")
    path = SCREEN_DIR / f"vision_{_timestamp()}.png"
    screenshot = pyautogui.screenshot()
    screenshot.save(path)
    _log(f"Captured screen to {path}")
    return {"image_path": str(path)}


def read_text(image_path: str) -> Dict[str, str]:
    """Run OCR on an image."""
    _require(pytesseract, "pytesseract/Pillow")
    text = pytesseract.image_to_string(Image.open(image_path))
    _log(f"OCR extracted {len(text)} characters from {image_path}")
    return {"image_path": image_path, "text": text}


def analyze_ui(image_path: str) -> str:
    """Describe the UI layout in the screenshot."""
    text_data = read_text(image_path)
    prompt = (
        "Given the OCR output below, describe the UI layout, key panels, "
        "and any important statuses:\n"
        f"{text_data['text']}"
    )
    description = brain.think(prompt, task_type="analysis", model="llama3:8b")
    _log(f"UI analysis generated for {image_path}")
    return description


def detect_console_errors(image_path: str) -> Dict[str, str]:
    """Detect potential console errors based on OCR text."""
    text_data = read_text(image_path)
    text = text_data["text"].lower()
    errors = "\n".join(line for line in text.splitlines() if "error" in line or "exception" in line)
    _log(f"Console errors detected: {bool(errors.strip())}")
    return {"image_path": image_path, "errors": errors}


def _require(module, name: str) -> None:
    if module is None:
        raise RuntimeError(f"{name} is required for vision_agent functionality.")


def _log(message: str) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.open("a", encoding="utf-8").write(f"[{datetime.utcnow().isoformat()}] {message}\n")


def _timestamp() -> str:
    return datetime.utcnow().strftime("%Y%m%d_%H%M%S")


__all__ = ["capture_screen", "read_text", "analyze_ui", "detect_console_errors"]

