"""Unity control utilities for ASTRA."""

from __future__ import annotations

import os
import platform
import subprocess
from datetime import datetime
from pathlib import Path

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT_DIR / "data" / "logs" / "unity.log"
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

UNITY_PATH = os.getenv("UNITY_PATH")


def launch_unity(project_path: str) -> None:
    """Launch the Unity editor for the specified project."""
    _run_unity(["-projectPath", project_path])


def run_editor_script(method_name: str) -> None:
    """Execute a Unity editor script method."""
    _run_unity(["-batchmode", "-executeMethod", method_name, "-quit"])


def close_unity() -> None:
    """Terminate Unity editor processes."""
    if platform.system().lower().startswith("win"):
        subprocess.run(["taskkill", "/F", "/IM", "Unity.exe"], check=False)
    else:
        subprocess.run(["pkill", "-f", "Unity"], check=False)
    _append_log("close_unity", "Issued Unity termination command.", "")


def _run_unity(args: list[str]) -> None:
    executable = _require_unity_path()
    cmd = [executable] + args
    completed = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
    )
    _append_log(" ".join(cmd), completed.stdout, completed.stderr)
    if completed.returncode != 0:
        raise RuntimeError(f"Unity command failed: {completed.stderr.strip()}")


def _require_unity_path() -> str:
    if not UNITY_PATH:
        raise RuntimeError("UNITY_PATH environment variable is not set.")
    return UNITY_PATH


def _append_log(command: str, stdout: str, stderr: str) -> None:
    timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(f"[{timestamp}] COMMAND: {command}\n")
        if stdout:
            handle.write(f"STDOUT:\n{stdout}\n")
        if stderr:
            handle.write(f"STDERR:\n{stderr}\n")
        handle.write("-" * 40 + "\n")


__all__ = ["launch_unity", "run_editor_script", "close_unity"]

