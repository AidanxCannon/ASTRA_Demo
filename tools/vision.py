"""Vision utilities using PyAutoGUI and pytesseract."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

from data import setup as data_setup

data_setup.ensure_directories()

try:  # pragma: no cover - optional deps
    import pyautogui
except ImportError:  # pragma: no cover
    pyautogui = None

try:  # pragma: no cover
    import pytesseract
    from PIL import Image
except ImportError:  # pragma: no cover
    pytesseract = None
    Image = None  # type: ignore

ROOT_DIR = Path(__file__).resolve().parents[1]
SCREENSHOT_DIR = ROOT_DIR / "data" / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


def capture_screen() -> Dict[str, Optional[str]]:
    """Capture the current screen and save it to the screenshots directory."""
    _ensure_pyautogui()
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    image_path = SCREENSHOT_DIR / f"screen_{timestamp}.png"
    screenshot = pyautogui.screenshot()
    screenshot.save(image_path)
    return {"text": None, "image_path": str(image_path)}


def read_text(image_path: str) -> Dict[str, Optional[str]]:
    """Read text from an image using pytesseract."""
    _ensure_pytesseract()
    img = Image.open(image_path)
    text = pytesseract.image_to_string(img)
    return {"text": text.strip(), "image_path": image_path}


def _ensure_pyautogui() -> None:
    if pyautogui is None:
        raise RuntimeError("pyautogui is not installed. Install it for vision capture.")


def _ensure_pytesseract() -> None:
    if pytesseract is None or Image is None:
        raise RuntimeError("pytesseract and Pillow are required for OCR functionality.")


__all__ = ["capture_screen", "read_text"]

