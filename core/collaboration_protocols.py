"""Protocol schemas for inter-agent communication."""

from __future__ import annotations

from typing import Dict

SCHEMAS = {
    "task_request": {"required": {"task_id", "details"}},
    "progress_update": {"required": {"task_id", "percent", "notes"}},
    "result_submission": {"required": {"task_id", "artifacts"}},
    "conflict_alert": {"required": {"resource", "details"}},
}


def verify_message_schema(message: Dict) -> bool:
    msg_type = message.get("type")
    if msg_type not in SCHEMAS:
        return False
    required = SCHEMAS[msg_type]["required"]
    return required.issubset(message.keys())


__all__ = ["SCHEMAS", "verify_message_schema"]
