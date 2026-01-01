"""Tamper-evident audit logging with a chained SHA256 hash."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Any, Dict

from data import setup as data_setup

from core import state_bus

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
AUDIT_LOG_DIR = ROOT_DIR / "data" / "logs" / "audit"
AUDIT_LOG_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_LOG_PATH = AUDIT_LOG_DIR / "audit.log"

EventPayload = Dict[str, Any]

_INITIAL_HASH = "0" * 64


class AuditLogger:
    """Append-only logger that chains entries for tamper evidence."""

    def __init__(self, log_path: Path = AUDIT_LOG_PATH) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()
        self._last_hash = self._scan_for_last_hash()

    def append(self, event_type: str, payload: EventPayload | None = None) -> Dict[str, Any]:
        payload = payload or {}
        timestamp = datetime.utcnow().isoformat()
        with self._lock:
            prev_hash = self._last_hash
            entry = {
                "timestamp": timestamp,
                "event_type": event_type,
                "payload": payload,
                "prev_hash": prev_hash,
            }
            entry_hash = self._build_hash(timestamp, event_type, payload, prev_hash)
            entry["hash"] = entry_hash
            with self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
            self._last_hash = entry_hash
        state_bus.publish("audit", entry)
        return entry

    def verify_chain(self) -> bool:
        if not self.log_path.exists():
            return True
        prev_hash = _INITIAL_HASH
        try:
            with self.log_path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    entry = json.loads(line)
                    expected = self._build_hash(
                        entry["timestamp"],
                        entry["event_type"],
                        entry.get("payload", {}),
                        prev_hash,
                    )
                    if entry.get("prev_hash") != prev_hash or entry.get("hash") != expected:
                        return False
                    prev_hash = entry["hash"]
        except (json.JSONDecodeError, KeyError):
            return False
        return True

    def _scan_for_last_hash(self) -> str:
        if not self.log_path.exists():
            return _INITIAL_HASH
        try:
            with self.log_path.open("r", encoding="utf-8") as handle:
                last_line = ""
                for line in handle:
                    if line.strip():
                        last_line = line
        except OSError:
            return _INITIAL_HASH
        if not last_line:
            return _INITIAL_HASH
        try:
            payload = json.loads(last_line)
        except json.JSONDecodeError:
            return _INITIAL_HASH
        return payload.get("hash", _INITIAL_HASH)

    @staticmethod
    def _build_hash(timestamp: str, event_type: str, payload: EventPayload, prev_hash: str) -> str:
        payload_blob = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        material = f"{timestamp}|{event_type}|{payload_blob}|{prev_hash}"
        return hashlib.sha256(material.encode("utf-8")).hexdigest()


LOGGER = AuditLogger()


def append(event_type: str, payload: EventPayload | None = None) -> Dict[str, Any]:
    return LOGGER.append(event_type, payload)


def verify_chain() -> bool:
    return LOGGER.verify_chain()


def log_plan_created(payload: EventPayload | None = None) -> Dict[str, Any]:
    return append("plan_created", payload)


def log_action_executed(payload: EventPayload | None = None) -> Dict[str, Any]:
    return append("action_executed", payload)


def log_result_observed(payload: EventPayload | None = None) -> Dict[str, Any]:
    return append("result_observed", payload)


def log_manual_override(payload: EventPayload | None = None) -> Dict[str, Any]:
    return append("manual_override", payload)


def log_approval_granted(payload: EventPayload | None = None) -> Dict[str, Any]:
    return append("approval_granted", payload)


def log_approval_denied(payload: EventPayload | None = None) -> Dict[str, Any]:
    return append("approval_denied", payload)


def log_pause(payload: EventPayload | None = None) -> Dict[str, Any]:
    return append("pause", payload)


def log_resume(payload: EventPayload | None = None) -> Dict[str, Any]:
    return append("resume", payload)


def log_update_instruction(payload: EventPayload | None = None) -> Dict[str, Any]:
    return append("update_instruction", payload)


def log_rollback(payload: EventPayload | None = None) -> Dict[str, Any]:
    return append("rollback", payload)


__all__ = [
    "append",
    "verify_chain",
    "log_plan_created",
    "log_action_executed",
    "log_result_observed",
    "log_manual_override",
    "log_approval_granted",
    "log_approval_denied",
    "log_pause",
    "log_resume",
    "log_update_instruction",
    "log_rollback",
]
