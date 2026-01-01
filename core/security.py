"""Security and sandboxing utilities for ASTRA."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from data import setup as data_setup
from core import role_permissions

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
WORKSPACE_DIR = ROOT_DIR / "workspace"
LOG_PATH = ROOT_DIR / "data" / "logs" / "security.log"

FORBIDDEN_PATTERNS: Iterable[str] = (
    "rm -rf /",
    "del c:\\",
    ":(){ :|:& };:",
    "shutdown -s",
    "format c:",
)


def sanitize_command(cmd: str) -> str:
    """Prevent obviously destructive commands."""
    lowered = cmd.lower()
    for pattern in FORBIDDEN_PATTERNS:
        if pattern in lowered:
            log_security_event(f"Blocked command: {cmd}", level="CRITICAL")
            raise ValueError("Command blocked by ASTRA security policy.")
    return cmd


def confirm_action(prompt_text: str, role: str | None = None) -> bool:
    """Ask the operator to confirm a high-risk action."""
    role_permissions.require_permission(role, "approve_changes")
    reply = input(f"{prompt_text} (y/N): ").strip().lower()
    approved = reply == "y"
    log_security_event(f"Operator confirmation for '{prompt_text}': {approved}", level="INFO")
    return approved


def safe_write(path: str | Path, content: str) -> None:
    """Write file contents only within the workspace directory."""
    target = Path(path).resolve()
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
    if WORKSPACE_DIR.resolve() not in target.parents and target != WORKSPACE_DIR.resolve():
        log_security_event(f"Attempted write outside workspace: {target}", level="WARN")
        raise PermissionError("Writes are restricted to the workspace directory.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    log_security_event(f"Wrote file within workspace: {target}", level="INFO")


def log_security_event(event: str, level: str = "INFO") -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.open("a", encoding="utf-8").write(f"[{level}] {event}\n")


__all__ = ["sanitize_command", "confirm_action", "safe_write", "log_security_event"]
