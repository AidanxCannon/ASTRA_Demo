"""Git helper actions exposed as a tool."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Dict, List

from . import BaseTool


class GitTool(BaseTool):
    name = "git"

    def __init__(self, repo_path: Path | None = None) -> None:
        self.repo_path = Path(repo_path or Path.cwd()).resolve()

    def run(self, payload: Dict[str, Any]):
        action = (payload.get("action") or "status").lower()
        if action == "status":
            return self._exec(["git", "status", "--short"])
        if action == "branch":
            name = payload.get("name")
            if name:
                return self._exec(["git", "checkout", "-b", name])
            return self._exec(["git", "branch", "--show-current"])
        if action == "commit":
            message = payload.get("message")
            if not message:
                return self._failure("GIT_COMMIT_MESSAGE", "Commit message is required.")
            files = payload.get("files")
            if files:
                add = self._exec(["git", "add", *files])
                if not add.ok:
                    return add
            else:
                add = self._exec(["git", "add", "-A"])
                if not add.ok:
                    return add
            return self._exec(["git", "commit", "-m", message])
        if action == "diff":
            args = payload.get("args") or []
            return self._exec(["git", "diff", *args])
        if action == "revert":
            target = payload.get("target")
            if not target:
                return self._failure("GIT_REVERT_TARGET", "Field 'target' is required.")
            return self._exec(["git", "revert", "--no-commit", target])
        return self._failure("GIT_UNKNOWN_ACTION", f"Unsupported action '{action}'.")

    def _exec(self, cmd: List[str]):
        try:
            completed = subprocess.run(
                cmd,
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                check=False,
            )
        except FileNotFoundError as exc:
            return self._failure("GIT_NOT_FOUND", str(exc))
        data = {"stdout": completed.stdout, "stderr": completed.stderr, "returncode": completed.returncode}
        if completed.returncode == 0:
            return self._success(data)
        return self._failure("GIT_COMMAND_FAILED", "Git command failed.", data)


__all__ = ["GitTool"]
