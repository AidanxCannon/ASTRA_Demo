"""Security gate enforcing approvals and sandbox execution."""

from __future__ import annotations

import os
import threading
import uuid
from datetime import datetime
from typing import Dict, Optional

from core import audit_logger, state_bus
from core.network_guard import NETWORK_GUARD
from core.sandbox import SANDBOX


class SecurityGate:
    """Central guard that mediates all real-world commands."""

    def __init__(self) -> None:
        self._pending: Dict[str, Dict[str, object]] = {}
        self._condition = threading.Condition()
        self.auto_mode = bool(os.getenv("ASTRA_AUTO_APPROVE"))

    # ------------------------------------------------------------------
    def precheck(self, command: str) -> bool:
        if not SANDBOX.is_allowed(command):
            return False
        for token in command.split():
            if token.startswith("http://") or token.startswith("https://"):
                if not NETWORK_GUARD.is_allowed(token):
                    return False
        return True

    def request_approval(self, command: str, user_role: str = "creator") -> Dict[str, object]:
        approval_id = f"approval-{uuid.uuid4().hex[:6]}"
        record = {
            "approval_id": approval_id,
            "command": command,
            "user_role": user_role,
            "status": "pending",
            "timestamp": datetime.utcnow().isoformat(),
        }
        with self._condition:
            self._pending[approval_id] = record
        state_bus.publish("approvals", {"event": "pending_approval", **record})
        return record

    def wait_for_decision(self, approval_id: str, timeout: Optional[int] = 300) -> Dict[str, object]:
        deadline = datetime.utcnow().timestamp() + (timeout or 300)
        with self._condition:
            while True:
                record = self._pending.get(approval_id)
                if record and record.get("status") in {"approved", "rejected"}:
                    return record
                remaining = deadline - datetime.utcnow().timestamp()
                if remaining <= 0:
                    record = self._pending.get(approval_id, {})
                    if record:
                        record["status"] = "timeout"
                    return record or {"approval_id": approval_id, "status": "timeout"}
                self._condition.wait(timeout=remaining)

    def handle_response(self, approval_id: str, approved: bool, approver: str = "creator") -> None:
        with self._condition:
            record = self._pending.get(approval_id)
            if not record:
                return
            record["status"] = "approved" if approved else "rejected"
            record["approver"] = approver
            record["response_time"] = datetime.utcnow().isoformat()
            self._condition.notify_all()
        state_bus.publish("approvals", {"event": "approval_response", **record})
        audit_logger.append(
            "approval_response",
            {"approval_id": approval_id, "approved": approved, "command": record["command"]},
        )

    def execute_with_gate(self, command: str, user_role: str = "creator") -> Dict[str, object]:
        if not self.precheck(command):
            return {"stdout": "", "stderr": "Command blocked by precheck.", "returncode": 126}
        approval = self.request_approval(command, user_role=user_role)
        if self.auto_mode:
            self.handle_response(approval["approval_id"], True, approver="auto")
        decision = self.wait_for_decision(approval["approval_id"])
        if decision.get("status") != "approved":
            audit_logger.append(
                "approval_denied",
                {"command": command, "approval_id": approval["approval_id"], "status": decision.get("status")},
            )
            return {"stdout": "", "stderr": "Command not approved.", "returncode": 125}
        result = SANDBOX.run(command, timeout=self._max_runtime())
        result["approval_id"] = approval["approval_id"]
        audit_logger.append(
            "command_executed",
            {
                "command": command,
                "returncode": result["returncode"],
                "approval_id": approval["approval_id"],
            },
        )
        state_bus.publish(
            "approvals",
            {
                "event": "command_complete",
                "approval_id": approval["approval_id"],
                "command": command,
                "returncode": result["returncode"],
            },
        )
        return result

    def _max_runtime(self) -> int:
        allowlist = SANDBOX.allowlist if hasattr(SANDBOX, "allowlist") else {}
        return int(allowlist.get("max_runtime_sec", 120))

    def set_auto_mode(self, enabled: bool) -> None:
        self.auto_mode = enabled


SECURITY_GATE = SecurityGate()


__all__ = ["SECURITY_GATE", "SecurityGate"]
