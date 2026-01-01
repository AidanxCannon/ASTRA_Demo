"""Centralized helpers for configuring persistent memory backends."""

from __future__ import annotations

import json
from pathlib import Path

try:  # pragma: no cover - optional dependency
    import chromadb
    from chromadb.config import Settings
except ImportError:  # pragma: no cover
    chromadb = None  # type: ignore[assignment]
    Settings = object  # type: ignore[misc, assignment]

ROOT_DIR = Path(__file__).resolve().parents[1]
CFG_PATH = ROOT_DIR / "data" / "config" / "chroma_settings.json"

DEFAULT_SETTINGS = {"anonymized_telemetry": False, "allow_reset": True}


def _load_chroma_settings() -> dict:
    if CFG_PATH.exists():
        try:
            return json.loads(CFG_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    CFG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CFG_PATH.write_text(json.dumps(DEFAULT_SETTINGS, indent=2), encoding="utf-8")
    return DEFAULT_SETTINGS.copy()


def get_chroma_client():
    if chromadb is None:
        raise RuntimeError("chromadb is required but not installed.")
    cfg = _load_chroma_settings()
    settings = Settings(
        anonymized_telemetry=cfg.get("anonymized_telemetry", False),
        allow_reset=cfg.get("allow_reset", True),
    )
    return chromadb.Client(settings)


__all__ = ["get_chroma_client"]
