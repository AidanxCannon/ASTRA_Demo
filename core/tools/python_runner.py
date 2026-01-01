"""Execute Python inside the managed virtual environment."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from . import BaseTool


class PythonRunnerTool(BaseTool):
    name = "python_runner"

    def __init__(self, venv_path: Path | None = None) -> None:
        self.venv_path = Path(venv_path or ".venv312").resolve()
        self.python_bin = self._detect_python()
        self.pip_bin = self._detect_pip()

    def run(self, payload: Dict[str, Any]):
        action = (payload.get("action") or "run").lower()
        if action == "run":
            return self._run_python(payload)
        if action == "module":
            module = payload.get("module")
            if not module:
                return self._failure("PY_MODULE_REQUIRED", "Field 'module' is required for module execution.")
            args = payload.get("args") or []
            cmd = [self.python_bin, "-m", module, *args]
            return self._exec(cmd, payload.get("cwd"))
        if action == "sync_requirements":
            requirements = payload.get("requirements") or "requirements.txt"
            cmd = [self.pip_bin, "install", "-r", requirements]
            return self._exec(cmd, payload.get("cwd"))
        return self._failure("PY_UNKNOWN_ACTION", f"Unsupported action '{action}'.")

    def _run_python(self, payload: Dict[str, Any]):
        code = payload.get("code")
        script = payload.get("script")
        args = payload.get("args") or []
        if code:
            cmd = [self.python_bin, "-c", code, *args]
        elif script:
            cmd = [self.python_bin, script, *args]
        else:
            return self._failure("PY_INPUT_REQUIRED", "Provide 'code' or 'script'.")
        return self._exec(cmd, payload.get("cwd"))

    def _exec(self, cmd: List[str], cwd: str | None) -> ToolResult:
        env = os.environ.copy()
        env["VIRTUAL_ENV"] = str(self.venv_path)
        env["PATH"] = f"{self.venv_path / 'Scripts'}{os.pathsep}{env['PATH']}" if os.name == "nt" else f"{self.venv_path / 'bin'}{os.pathsep}{env['PATH']}"
        completed = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        data = {"stdout": completed.stdout, "stderr": completed.stderr, "returncode": completed.returncode}
        if completed.returncode == 0:
            return self._success(data)
        return self._failure("PY_COMMAND_FAILED", "Python execution failed.", data)

    def _detect_python(self) -> str:
        if os.name == "nt":
            candidate = self.venv_path / "Scripts" / "python.exe"
        else:
            candidate = self.venv_path / "bin" / "python"
        if candidate.exists():
            return str(candidate)
        return sys.executable

    def _detect_pip(self) -> str:
        if os.name == "nt":
            candidate = self.venv_path / "Scripts" / "pip.exe"
        else:
            candidate = self.venv_path / "bin" / "pip"
        if candidate.exists():
            return str(candidate)
        return shutil.which("pip") or (self.venv_path / "pip").as_posix()


__all__ = ["PythonRunnerTool"]
