"""Utilities for capturing and analyzing the local UI/console."""

from __future__ import annotations

import base64
import json
import time
from pathlib import Path

import pyautogui
import pytesseract
import requests
from PIL import Image

SS_DIR = Path("data/screenshots")
SS_DIR.mkdir(parents=True, exist_ok=True)


def capture_screen(name_prefix: str = "astra") -> str:
    ts = time.strftime("%Y%m%d-%H%M%S")
    path = SS_DIR / f"{name_prefix}_{ts}.png"
    img = pyautogui.screenshot()
    img.save(path)
    return str(path)


def ocr_text(image_path: str | Path) -> str:
    return pytesseract.image_to_string(Image.open(image_path))


def _ollama_vision_available() -> bool:
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        return "bakllava" in response.text
    except Exception:
        return False


def analyze_with_ollama_vision(
    image_path: str | Path,
    prompt: str = "Describe UI issues and visual improvements.",
) -> str | None:
    if not _ollama_vision_available():
        return None

    with open(image_path, "rb") as handle:
        b64 = base64.b64encode(handle.read()).decode("utf-8")

    payload = {"model": "bakllava", "prompt": prompt, "images": [b64], "stream": False}
    response = requests.post("http://localhost:11434/api/generate", json=payload, timeout=120)
    try:
        return response.json().get("response", "")
    except Exception:
        return None


def analyze_ui_and_console(image_path: str | Path) -> dict:
    text = ocr_text(image_path)
    lines = [line for line in text.splitlines() if line.strip()]
    errors = [line for line in lines if any(keyword in line.lower() for keyword in ("error", "exception", "failed"))]
    vision_summary = analyze_with_ollama_vision(image_path) or ""

    suggestions = []
    if errors:
        suggestions.append("Console shows possible errors:\n- " + "\n- ".join(errors[:8]))
    if vision_summary:
        suggestions.append("Visual suggestions (vision model):\n" + vision_summary)

    return {
        "image_path": str(image_path),
        "ocr_preview": "\n".join(lines[:30]),
        "errors_found": errors[:20],
        "suggestions": suggestions,
    }


__all__ = [
    "capture_screen",
    "ocr_text",
    "analyze_with_ollama_vision",
    "analyze_ui_and_console",
]
