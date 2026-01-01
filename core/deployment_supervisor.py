"""Overseer for deployment approvals."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from core.deployment_engine import DEPLOYMENT_ENGINE
from core import role_permissions

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT_DIR / "data" / "logs" / "deployment_supervisor.log"
ALLOW_FILE = ROOT_DIR / "data" / "config" / "deployment_targets.json"


class DeploymentSupervisor:
    def __init__(self) -> None:
        self.allow_list = self._load_allowlist()

    def process_plan(self, target: str, role: str | None = None) -> bool:
        if target not in self.allow_list:
            print(f"Target {target} not permitted.")
            return False
        action_key = "deploy_local" if target.lower() == "local" else f"deploy_{target.lower()}"
        try:
            role_permissions.require_permission(role, action_key)
        except PermissionError:
            role_permissions.require_permission(role, "approve_changes")
        reply = input(f"Approve deployment to {target}? (y/N): ").strip().lower()
        if reply == "y":
            DEPLOYMENT_ENGINE.run_deployment(target)
            self._log(f"Approved deployment to {target}")
            return True
        self._log(f"Rejected deployment to {target}")
        return False

    def _load_allowlist(self):
        if ALLOW_FILE.exists():
            try:
                return json.loads(ALLOW_FILE.read_text(encoding="utf-8")).get("allowed", ["local"])
            except json.JSONDecodeError:
                pass
        return ["local"]

    def _log(self, message: str) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        LOG_PATH.open("a", encoding="utf-8").write(
            f"[{datetime.utcnow().isoformat()}] {message}\n"
        )


DEPLOYMENT_SUPERVISOR = DeploymentSupervisor()


__all__ = ["DeploymentSupervisor", "DEPLOYMENT_SUPERVISOR"]
