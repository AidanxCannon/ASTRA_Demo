"""Shell command utilities for ASTRA."""

from __future__ import annotations

import os
import platform
import shlex
import subprocess
from pathlib import Path
from typing import Iterable, Union

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
WORKSPACE_DIR = ROOT_DIR / "workspace"


def run(cmd: Union[str, Iterable[str]]) -> dict:
    """Execute a command via PowerShell (Windows) or Bash (others)."""
    return _run_command(cmd, cwd=ROOT_DIR)


def run_in_workspace(cmd: Union[str, Iterable[str]]) -> dict:
    """Execute a command inside the workspace directory."""
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
    return _run_command(cmd, cwd=WORKSPACE_DIR)


def _run_command(cmd: Union[str, Iterable[str]], cwd: Path) -> dict:
    command_str = _normalize_command(cmd)
    shell_cmd = _build_shell_command(command_str)
    completed = subprocess.run(
        shell_cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "returncode": completed.returncode,
        "success": completed.returncode == 0,
    }


def _normalize_command(cmd: Union[str, Iterable[str]]) -> str:
    if isinstance(cmd, str):
        return cmd
    return " ".join(shlex.quote(part) for part in cmd)


def _build_shell_command(command: str) -> list[str]:
    if platform.system().lower().startswith("win"):
        shell_exe = os.environ.get("ComSpec", "powershell")
        return [shell_exe, "-NoProfile", "-Command", command]
    return ["bash", "-lc", command]


__all__ = ["run", "run_in_workspace"]

