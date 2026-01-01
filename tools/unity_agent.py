"""Unity automation agent for ASTRA."""

from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT_DIR / "data" / "logs" / "unity_agent.log"
SETTINGS_PATH = ROOT_DIR / "ui" / "astra_settings.json"
CONSOLE_LOG = ROOT_DIR / "data" / "logs" / "unity.log"


def launch_unity(project_path: str) -> None:
    """Launch Unity with the specified project."""
    _run_unity_command(["-projectPath", project_path])


def run_editor_script(method_name: str, project_path: str | None = None) -> None:
    """Execute a Unity editor method."""
    args = ["-batchmode", "-executeMethod", method_name, "-quit"]
    if project_path:
        args = ["-projectPath", project_path] + args
    _run_unity_command(args)


def read_console_log() -> str:
    """Read Unity console log output."""
    if CONSOLE_LOG.exists():
        return CONSOLE_LOG.read_text(encoding="utf-8")
    return ""


def close_unity() -> None:
    """Attempt to close Unity processes."""
    subprocess.run(["taskkill", "/F", "/IM", "Unity.exe"], check=False)
    _log("Issued Unity close command.")


def _run_unity_command(arguments: list[str]) -> None:
    executable = _unity_path()
    cmd = [executable] + arguments
    completed = subprocess.run(cmd, capture_output=True, text=True, check=False)
    _log(
        f"Ran: {' '.join(cmd)}\nSTDOUT:{completed.stdout}\nSTDERR:{completed.stderr}",
        level="ERROR" if completed.returncode else "INFO",
    )
    if completed.returncode != 0:
        raise RuntimeError(f"Unity command failed: {completed.stderr.strip()}")


def _unity_path() -> str:
    if SETTINGS_PATH.exists():
        try:
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            path = data.get("unity_path") or data.get("UNITY_PATH")
            if path:
                return path
        except json.JSONDecodeError:
            pass
    env_path = os.getenv("UNITY_PATH")
    if env_path:
        return env_path
    raise RuntimeError("UNITY_PATH not configured.")


def _log(message: str, level: str = "INFO") -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.open("a", encoding="utf-8").write(
        f"[{datetime.utcnow().isoformat()}] [{level}] {message}\n"
    )


__all__ = ["launch_unity", "run_editor_script", "read_console_log", "close_unity"]

