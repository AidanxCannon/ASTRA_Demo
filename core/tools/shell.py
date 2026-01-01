"""Shell execution helper tool."""

from __future__ import annotations

import os
import shlex
import subprocess
from typing import Any, Dict, List, Sequence

from . import BaseTool


class ShellTool(BaseTool):
    name = "shell"

    def __init__(self, default_cwd: str | None = None) -> None:
        self.default_cwd = default_cwd or os.getcwd()

    def run(self, payload: Dict[str, Any]):
        command = payload.get("command")
        if not command:
            return self._failure("SHELL_COMMAND_REQUIRED", "Field 'command' is required.")
        timeout = int(payload.get("timeout", 60))
        cwd = payload.get("cwd") or self.default_cwd
        env = os.environ.copy()
        env.update(payload.get("env") or {})
        capture = payload.get("capture", True)
        shell = isinstance(command, str)
        if not shell:
            cmd_list = self._ensure_sequence(command)
        else:
            cmd_list = command

        try:
            completed = subprocess.run(
                cmd_list,
                cwd=cwd,
                env=env,
                timeout=timeout,
                capture_output=capture,
                text=True,
                shell=shell,
            )
        except subprocess.TimeoutExpired as exc:
            return self._failure("SHELL_TIMEOUT", "Command timed out.", {"stdout": exc.stdout, "stderr": exc.stderr})

        data = {
            "returncode": completed.returncode,
            "stdout": completed.stdout if capture else "",
            "stderr": completed.stderr if capture else "",
        }
        ok = completed.returncode == 0
        if ok:
            return self._success(data)
        return self._failure("SHELL_NONZERO_EXIT", "Command exited with non-zero status.", data)

    def _ensure_sequence(self, value: Any) -> Sequence[str]:
        if isinstance(value, (list, tuple)):
            return value
        if isinstance(value, str):
            return shlex.split(value)
        raise ValueError("Command must be a string or sequence.")


__all__ = ["ShellTool"]
