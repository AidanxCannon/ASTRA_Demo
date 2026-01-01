"""Automated smoke tests for sandboxed real-mode tasks."""

from __future__ import annotations

import uuid
from typing import Dict, List

from core import audit_logger, controller
from core.rollback_manager import rollback_to, verify_integrity
from core.security_gate import SECURITY_GATE
from core.task_templates import TASK_TEMPLATES


def run(auto_approve: bool = False, templates: Dict[str, str] | None = None) -> List[Dict[str, object]]:
    templates = templates or TASK_TEMPLATES
    previous_mode = controller.SIMULATION_MODE
    controller.SIMULATION_MODE = False
    SECURITY_GATE.set_auto_mode(auto_approve)
    records: List[Dict[str, object]] = []
    try:
        for key, goal in templates.items():
            task_id = f"real-{key}-{uuid.uuid4().hex[:6]}"
            controller.handle_goal(goal, task_id=task_id)
            records.append({"task_id": task_id, "goal": goal})
    finally:
        controller.SIMULATION_MODE = previous_mode
        SECURITY_GATE.set_auto_mode(False)
    audit_ok = audit_logger.verify_chain()
    rollback_ok = verify_integrity()
    records.append({"audit_ok": audit_ok, "rollback_ok": rollback_ok})
    return records


__all__ = ["run"]
