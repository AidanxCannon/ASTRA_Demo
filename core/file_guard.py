"""File-system guard utilities for sandboxed operations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from data import setup as data_setup

from core.sandbox import SANDBOX_BASE

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT_DIR / "data" / "logs" / "file_guard.log"
SAFE_READ_DIRS: Iterable[Path] = (SANDBOX_BASE.resolve(), (ROOT_DIR / "data").resolve())


def safe_write(path: str | Path, data: str, encoding: str = "utf-8") -> Path:
    target = _resolve(path)
    if detect_outside_access(target):
        raise PermissionError(f"Write outside sandbox denied: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(data, encoding=encoding)
    _log("write", target)
    return target


def safe_read(path: str | Path, encoding: str = "utf-8") -> str:
    target = _resolve(path)
    if not _is_safe_read_path(target):
        raise PermissionError(f"Read outside allowed directories: {target}")
    text = target.read_text(encoding=encoding)
    _log("read", target)
    return text


def detect_outside_access(path: str | Path) -> bool:
    target = _resolve(path)
    return not str(target).startswith(str(SANDBOX_BASE.resolve()))


def _resolve(path: str | Path) -> Path:
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = SANDBOX_BASE / candidate
    return candidate.resolve()


def _is_safe_read_path(path: Path) -> bool:
    resolved = path.resolve()
    return any(str(resolved).startswith(str(allowed)) for allowed in SAFE_READ_DIRS)


def _log(operation: str, path: Path) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.open("a", encoding="utf-8").write(
        json.dumps({"operation": operation, "path": str(path)}) + "\n"
    )


__all__ = ["safe_write", "safe_read", "detect_outside_access"]
