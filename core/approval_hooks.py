"""Bridge UI approval actions to the SecurityGate."""

from __future__ import annotations

from typing import Dict

from core import audit_logger, state_bus
from core.security_gate import SECURITY_GATE


def approve(approval_id: str, approver: str = "creator") -> None:
    SECURITY_GATE.handle_response(approval_id, True, approver=approver)


def reject(approval_id: str, approver: str = "creator") -> None:
    SECURITY_GATE.handle_response(approval_id, False, approver=approver)


def _on_state_bus(entry: Dict[str, object]) -> None:
    data = entry.get("data", {})
    if data.get("event") != "ui_decision":
        return
    approval_id = data.get("approval_id")
    if not approval_id:
        return
    approved = bool(data.get("approved"))
    approver = data.get("approver", "creator")
    SECURITY_GATE.handle_response(approval_id, approved, approver=approver)
    audit_logger.append(
        "ui_decision",
        {"approval_id": approval_id, "approved": approved, "approver": approver},
    )


state_bus.subscribe("approvals", _on_state_bus)


__all__ = ["approve", "reject"]
