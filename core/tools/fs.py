"""Filesystem tool with guarded read/write/glob helpers."""

from __future__ import annotations

import fnmatch
from pathlib import Path
from typing import Any, Dict, List

from . import BaseTool


class FileSystemTool(BaseTool):
    name = "fs"

    def __init__(self, root: Path | None = None, allow_writes: bool = True) -> None:
        self.root = Path(root or Path.cwd()).resolve()
        self.allow_writes = allow_writes

    def run(self, payload: Dict[str, Any]):
        action = (payload.get("action") or "read").lower()
        target = payload.get("path")
        if action in {"read", "write"} and not target:
            return self._failure("FS_PATH_REQUIRED", "Field 'path' is required.")
        if action == "read":
            try:
                resolved = self._resolve_path(target)
            except ValueError as exc:
                return self._failure("FS_GUARD", str(exc))
            if not resolved.exists():
                return self._failure("FS_NOT_FOUND", f"{target} not found.")
            return self._success({"path": str(resolved), "content": resolved.read_text(encoding=payload.get("encoding", "utf-8"))})
        if action == "write":
            if not self.allow_writes:
                return self._failure("FS_READ_ONLY", "Writes are disabled in this context.")
            try:
                resolved = self._resolve_path(target)
            except ValueError as exc:
                return self._failure("FS_GUARD", str(exc))
            resolved.parent.mkdir(parents=True, exist_ok=True)
            resolved.write_text(payload.get("content", ""), encoding=payload.get("encoding", "utf-8"))
            return self._success({"path": str(resolved), "bytes": resolved.stat().st_size})
        if action == "glob":
            pattern = payload.get("pattern", "*")
            matches = self._glob(pattern)
            return self._success({"matches": [str(match) for match in matches]})
        return self._failure("FS_UNKNOWN_ACTION", f"Unsupported action '{action}'.")

    def _resolve_path(self, target: str) -> Path:
        candidate = (self.root / target).resolve()
        if not str(candidate).startswith(str(self.root)):
            raise ValueError("Attempted to access path outside allowed root.")
        return candidate

    def _glob(self, pattern: str) -> List[Path]:
        results: List[Path] = []
        for path in self.root.rglob("*"):
            if fnmatch.fnmatch(path.name, pattern):
                results.append(path)
        return results


__all__ = ["FileSystemTool"]
