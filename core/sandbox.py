"""Sandboxed command runner for real-world integrations."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
SANDBOX_BASE = ROOT_DIR / "sandbox_workspace"
SANDBOX_BASE.mkdir(parents=True, exist_ok=True)
LOG_PATH = ROOT_DIR / "data" / "logs" / "sandbox_exec.log"
ALLOWLIST_PATH = ROOT_DIR / "data" / "config" / "allowlist.json"

DEFAULT_ALLOWLIST = {
    "commands": ["python", "pytest", "node", "npm", "git", "dir", "echo"],
    "extensions": [".py", ".js", ".md", ".txt"],
    "max_runtime_sec": 120,
}

DENY_KEYWORDS = {"format", "shutdown", "del C:", "netsh", "reg ", "Remove-Item", "rd /s", "rm -rf"}


class Sandbox:
    """Executes commands inside sandbox_workspace with basic allow-list enforcement."""

    def __init__(self, base_path: Path = SANDBOX_BASE) -> None:
        self.base_path = base_path
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.allowlist = self._load_allowlist()

    def run(self, command: str, timeout: int | None = 30) -> Dict[str, object]:
        timeout = min(timeout or 30, self.allowlist.get("max_runtime_sec", 120))
        if not self._is_allowed(command):
            result = {
                "stdout": "",
                "stderr": "Command rejected by sandbox policy.",
                "returncode": 126,
            }
            self._log(command, result)
            return result

        try:
            completed = subprocess.run(
                command,
                shell=True,
                cwd=self.base_path,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            result = {
                "stdout": completed.stdout,
                "stderr": completed.stderr,
                "returncode": completed.returncode,
            }
        except subprocess.TimeoutExpired as exc:
            result = {"stdout": exc.stdout or "", "stderr": "Command timed out.", "returncode": 124}
        self._log(command, result)
        return result

    def is_allowed(self, command: str) -> bool:
        return self._is_allowed(command)

    # -- helpers ---------------------------------------------------------
    def _load_allowlist(self) -> Dict[str, object]:
        if ALLOWLIST_PATH.exists():
            try:
                return json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
        return DEFAULT_ALLOWLIST.copy()

    def _is_allowed(self, command: str) -> bool:
        normalized = command.lower().strip()
        if any(keyword.lower() in normalized for keyword in DENY_KEYWORDS):
            return False

        tokens = normalized.split()
        if not tokens:
            return False
        head = tokens[0]
        if head not in self.allowlist.get("commands", []):
            return False

        for token in tokens[1:]:
            if token.startswith("-"):
                continue
            suffix = Path(token).suffix.lower()
            if suffix and suffix not in self.allowlist.get("extensions", []):
                return False
        return True

    def _log(self, command: str, result: Dict[str, object]) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        LOG_PATH.open("a", encoding="utf-8").write(
            json.dumps(
                {
                    "timestamp": datetime.utcnow().isoformat(),
                    "command": command,
                    "stdout": result.get("stdout", ""),
                    "stderr": result.get("stderr", ""),
                    "returncode": result.get("returncode"),
                },
                ensure_ascii=False,
            )
            + "\n"
        )


SANDBOX = Sandbox()


__all__ = ["Sandbox", "SANDBOX"]
