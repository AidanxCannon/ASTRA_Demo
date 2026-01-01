"""Role-based permissions for ASTRA operations."""

from __future__ import annotations

import json
import os
from pathlib import Path
from threading import Lock
from typing import Dict, List

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
PERMISSIONS_PATH = ROOT_DIR / "data" / "config" / "permissions.json"

DEFAULT_PERMISSIONS: Dict[str, List[str]] = {
    "creator": ["*"],
    "admin": [
        "read_logs",
        "approve_changes",
        "run_builds",
        "deploy_local",
        "pause",
        "resume",
        "inject_instruction",
    ],
    "user": ["chat", "view_status", "view_logs"],
}

_lock = Lock()
_cache: Dict[str, List[str]] | None = None


def load_permissions() -> Dict[str, List[str]]:
    global _cache
    with _lock:
        if _cache is not None:
            return _cache
        if PERMISSIONS_PATH.exists():
            try:
                data = json.loads(PERMISSIONS_PATH.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                data = DEFAULT_PERMISSIONS
        else:
            data = DEFAULT_PERMISSIONS
            save_permissions(data)
        _cache = data
        return data


def save_permissions(permissions: Dict[str, List[str]]) -> None:
    global _cache
    with _lock:
        PERMISSIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
        PERMISSIONS_PATH.write_text(json.dumps(permissions, indent=2), encoding="utf-8")
        _cache = permissions


def resolve_role(role: str | None = None) -> str:
    if role:
        return role.lower()
    return os.environ.get("ASTRA_ACTIVE_ROLE", "creator").lower()


def check_permission(role: str | None, action: str) -> bool:
    permissions = load_permissions()
    resolved = resolve_role(role)
    actions = permissions.get(resolved, [])
    if "*" in actions:
        return True
    return action in actions


def require_permission(role: str | None, action: str) -> None:
    if not check_permission(role, action):
        resolved = resolve_role(role)
        raise PermissionError(f"Role '{resolved}' is not permitted to perform '{action}'.")


__all__ = ["load_permissions", "save_permissions", "check_permission", "require_permission", "resolve_role"]
