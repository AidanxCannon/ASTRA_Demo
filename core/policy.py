"""Interaction policy enforcement for ASTRA."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT_DIR / "data" / "config" / "policy.json"

DEFAULT_POLICY: Dict[str, Any] = {
    "creator_name": "Creator",
    "address_creator_formally": True,
    "must_clarify_on_ambiguity": True,
    "always_explain_actions": True,
    "show_reasoning_to_creator": True,
    "allow_live_interrupts": True,
    "enable_self_optimization": False,
}

_policy_cache: Dict[str, Any] | None = None


def load_policy() -> Dict[str, Any]:
    global _policy_cache
    if _policy_cache is not None:
        return _policy_cache
    if POLICY_PATH.exists():
        try:
            data = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = DEFAULT_POLICY.copy()
    else:
        data = DEFAULT_POLICY.copy()
        save_policy(data)
    _policy_cache = {**DEFAULT_POLICY, **data}
    return _policy_cache


def save_policy(policy: Dict[str, Any]) -> None:
    global _policy_cache
    POLICY_PATH.parent.mkdir(parents=True, exist_ok=True)
    POLICY_PATH.write_text(json.dumps(policy, indent=2), encoding="utf-8")
    _policy_cache = policy


def greet_creator() -> str:
    policy = load_policy()
    return f"Hello, {policy.get('creator_name', 'Creator')}."


def must_clarify() -> bool:
    return bool(load_policy().get("must_clarify_on_ambiguity", True))


def must_show_reasoning() -> bool:
    return bool(load_policy().get("show_reasoning_to_creator", True))


def address(text: str) -> str:
    policy = load_policy()
    name = policy.get("creator_name", "Creator")
    if policy.get("address_creator_formally", True):
        return f"{name}, {text}"
    return f"{name}! {text}"


def self_optimization_enabled() -> bool:
    return bool(load_policy().get("enable_self_optimization", False))


__all__ = [
    "load_policy",
    "save_policy",
    "greet_creator",
    "must_clarify",
    "must_show_reasoning",
    "address",
    "self_optimization_enabled",
]
