"""Safety hooks guarding ASTRA's self-modifications."""

from __future__ import annotations

import shutil
from pathlib import Path

FORBIDDEN_SNIPPETS = ("import os", "shutil.rmtree", "rm -rf", "subprocess.run(['rm'])")


def verify_safe_code_diff(diff_text: str) -> None:
    lowered = diff_text.lower()
    for snippet in FORBIDDEN_SNIPPETS:
        if snippet in lowered:
            raise ValueError(f"Unsafe modification detected containing '{snippet}'.")


def require_user_approval_for_core_changes() -> None:
    reply = input("Skill upgrade touches core behavior. Approve? (y/N): ").strip().lower()
    if reply != "y":
        raise PermissionError("User declined the modification.")


def backup_before_overwrite(path: Path) -> None:
    backup_path = path.with_suffix(".bak")
    shutil.copy2(path, backup_path)


__all__ = ["verify_safe_code_diff", "require_user_approval_for_core_changes", "backup_before_overwrite"]
