"""Action orchestration system for ASTRA."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from core import brain, controller, web_research
from data import setup as data_setup
from tools import browser, fs, shell, unity, vision

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT_DIR / "data" / "logs" / "actions.log"


def run_action(command_text: str) -> Dict[str, Any]:
    """Route a natural-language instruction to the appropriate tool."""
    command = command_text.strip()
    tool = _detect_tool(command)

    if tool == "shell":
        result = shell.run(command)
    elif tool == "browser":
        url = _extract_url(command) or "https://example.com"
        result = browser.capture_console_logs(url)
    elif tool == "fs":
        result = {"stdout": fs.read_file(command.split(maxsplit=1)[-1]), "stderr": "", "success": True}
    elif tool == "unity":
        unity.launch_unity(command.replace("unity", "").strip() or str(ROOT_DIR))
        result = {"stdout": "Unity launch initiated.", "stderr": "", "success": True}
    elif tool == "vision":
        capture = vision.capture_screen()
        result = {"stdout": str(capture), "stderr": "", "success": True}
    elif tool == "vision":
        result = controller.inspect_current_ui()
    elif tool == "research":
        query = command.replace("research", "").replace("look up", "").strip() or command
        result = {"results": web_research.search_and_summarize(query)}
    else:
        result = {"stdout": f"No tool matched for: {command}", "stderr": "", "success": False}

    summary = summarize_action(result)
    record_action(command, result, summary)
    return {"tool": tool, "result": result, "summary": summary}


def summarize_action(result: Dict[str, Any]) -> str:
    """Describe an action's outcome using the reasoning model."""
    prompt = (
        "Summarize the following ASTRA tool result in one sentence so a human operator "
        "can understand what happened:\n"
        f"{json.dumps(result, ensure_ascii=False, indent=2)}"
    )
    return brain.think(prompt, task_type="analysis", model="phi3:3.8b")


def record_action(command: str, result: Dict[str, Any], summary: str) -> None:
    """Append a structured log entry for every action."""
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "command": command,
        "result": result,
        "summary": summary,
    }
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _detect_tool(command: str) -> str:
    lowered = command.lower()
    if any(keyword in lowered for keyword in ("run", "build", "execute", "shell")):
        return "shell"
    if any(keyword in lowered for keyword in ("browser", "http", "https", "open url")):
        return "browser"
    if any(keyword in lowered for keyword in ("file", "write", "read", "folder", "directory")):
        return "fs"
    if "unity" in lowered:
        return "unity"
    if any(keyword in lowered for keyword in ("vision", "screen", "screenshot", "ocr", "inspect ui")):
        return "vision"
    if any(keyword in lowered for keyword in ("research", "look up", "search web")):
        return "research"
    return "shell"


def _extract_url(command: str) -> str | None:
    for token in command.split():
        if token.startswith("http://") or token.startswith("https://"):
            return token
    return None


__all__ = ["run_action", "summarize_action", "record_action"]
