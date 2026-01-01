"""Executor module that dispatches subtasks to ASTRA's tool layer."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from data import setup as data_setup
from tools import browser, fs, shell, unity

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT_DIR / "data" / "logs"
WORKSPACE_DIR = ROOT_DIR / "workspace"


def execute(subtask: Dict[str, Any] | str) -> Dict[str, Any]:
    """Execute a subtask dictionary or plain text description."""
    description, metadata = _normalize_subtask(subtask)
    tool_name = _choose_tool(description)

    try:
        if tool_name == "shell":
            command = metadata.get("command") or f'echo "{description}"'
            result = shell.run(command)
        elif tool_name == "fs":
            path = metadata.get("path") or WORKSPACE_DIR / "notes.txt"
            content = metadata.get("content") or description
            fs.append_file(path, f"{content}\n")
            result = {
                "stdout": f"Wrote {len(content)} chars to {path}",
                "stderr": "",
                "success": True,
            }
        elif tool_name == "browser":
            url = metadata.get("url") or "https://example.com"
            capture = browser.capture_console_logs(url)
            result = {
                "stdout": "\n".join(capture.get("logs", [])),
                "stderr": "",
                "success": True,
            }
        elif tool_name == "unity":
            project_path = metadata.get("project_path") or str(WORKSPACE_DIR)
            unity.launch_unity(project_path)
            result = {
                "stdout": f"Launched Unity for {project_path}",
                "stderr": "",
                "success": True,
            }
        else:
            result = {
                "stdout": f"No matching tool. Description logged: {description}",
                "stderr": "",
                "success": True,
            }
    except Exception as exc:  # pragma: no cover - defensive path
        result = {"stdout": "", "stderr": str(exc), "success": False}

    _append_log(description, tool_name, result)
    return result


def _normalize_subtask(subtask: Dict[str, Any] | str) -> tuple[str, Dict[str, Any]]:
    if isinstance(subtask, str):
        return subtask, {"description": subtask}
    description = subtask.get("description") or ""
    return description, subtask


def _choose_tool(description: str) -> str:
    text = description.lower()
    if any(keyword in text for keyword in ("run", "build")):
        return "shell"
    if any(keyword in text for keyword in ("file", "write")):
        return "fs"
    if any(keyword in text for keyword in ("browser", "inspect")):
        return "browser"
    if "unity" in text:
        return "unity"
    return "shell"


def _append_log(description: str, tool_name: str, result: Dict[str, Any]) -> None:
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    log_path = LOG_DIR / f"{timestamp}.log"
    log_entry = {
        "timestamp": timestamp,
        "tool": tool_name,
        "description": description,
        "result": result,
    }
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(log_entry, ensure_ascii=False) + "\n")


__all__ = ["execute"]

