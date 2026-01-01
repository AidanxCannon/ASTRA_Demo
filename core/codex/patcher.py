"""Deterministic file patcher with hash validation and rebase helpers."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


@dataclass
class FilePatch:
    path: str
    before_hash: str
    after_text: str
    rationale: str = ""

    def to_dict(self) -> Dict[str, str]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: Dict[str, str]) -> "FilePatch":
        return cls(
            path=payload["path"],
            before_hash=payload["before_hash"],
            after_text=payload["after_text"],
            rationale=payload.get("rationale", ""),
        )


class Patcher:
    def __init__(self, root: Path | str = ".") -> None:
        self.root = Path(root)

    def propose(self, path: str, after_text: str, rationale: str = "", *, base: Optional[str] = None) -> FilePatch:
        file_path = self.root / path
        before_text = _read(file_path)
        before_hash = base or _sha256(before_text)
        return FilePatch(path=path, before_hash=before_hash, after_text=after_text, rationale=rationale)

    def apply(self, patches: Iterable[FilePatch]) -> Dict[str, List[Dict[str, str]]]:
        applied: List[Dict[str, str]] = []
        rebased: List[Dict[str, str]] = []
        errors: List[Dict[str, str]] = []

        for patch in patches:
            file_path = self.root / patch.path
            current_text = _read(file_path)
            current_hash = _sha256(current_text)
            if current_hash != patch.before_hash:
                rebased_patch = FilePatch(
                    path=patch.path,
                    before_hash=current_hash,
                    after_text=patch.after_text,
                    rationale=patch.rationale,
                )
                rebased.append(
                    {
                        "path": patch.path,
                        "current_hash": current_hash,
                        "expected_hash": patch.before_hash,
                        "rebased_patch": rebased_patch.to_dict(),
                    }
                )
                continue
            try:
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_text(patch.after_text, encoding="utf-8")
                applied.append({"path": patch.path, "after_hash": _sha256(patch.after_text)})
            except OSError as exc:
                errors.append({"path": patch.path, "error": str(exc)})
        return {"applied": applied, "rebased": rebased, "errors": errors}

    def save_proposal(self, patches: Iterable[FilePatch], output: Path | str) -> Path:
        path = Path(output)
        payload = [patch.to_dict() for patch in patches]
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def load_proposal(self, path: Path | str) -> List[FilePatch]:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return [FilePatch.from_dict(item) for item in payload]


PATCHER = Patcher()


__all__ = ["FilePatch", "Patcher", "PATCHER"]
