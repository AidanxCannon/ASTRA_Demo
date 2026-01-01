"""System interface utilities for ASTRA."""

from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path
from typing import List

import psutil  # type: ignore

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT_DIR / "data" / "logs" / "system.log"


def open_app(path_or_name: str) -> bool:
    """Open an executable application."""
    try:
        subprocess.Popen(path_or_name, shell=True)
        _log(f"Opened application: {path_or_name}")
        return True
    except Exception as exc:  # pragma: no cover
        _log(f"Failed to open {path_or_name}: {exc}", level="ERROR")
        return False


def close_app(name: str) -> bool:
    """Attempt to terminate processes matching the given name."""
    success = False
    for proc in psutil.process_iter(["name"]):
        if name.lower() in (proc.info["name"] or "").lower():
            try:
                proc.terminate()
                success = True
            except psutil.Error as exc:
                _log(f"Failed to terminate {name}: {exc}", level="WARN")
    _log(f"Terminate request for {name}: {success}")
    return success


def list_processes(limit: int = 20) -> List[dict]:
    """Return a snapshot of running processes."""
    processes = []
    for proc in psutil.process_iter(["pid", "name", "cpu_percent"]):
        processes.append(proc.info)
        if len(processes) >= limit:
            break
    _log(f"Listed {len(processes)} processes.")
    return processes


def run_powershell(command: str) -> dict:
    """Execute a PowerShell command and capture output."""
    try:
        completed = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            check=False,
        )
        result = {
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "returncode": completed.returncode,
        }
    except Exception as exc:  # pragma: no cover
        result = {"stdout": "", "stderr": str(exc), "returncode": -1}
    _log(f"PowerShell executed: {command} -> {result['returncode']}")
    return result


def _log(message: str, level: str = "INFO") -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.open("a", encoding="utf-8").write(
        f"[{datetime.utcnow().isoformat()}] [{level}] {message}\n"
    )


__all__ = ["open_app", "close_app", "list_processes", "run_powershell"]

