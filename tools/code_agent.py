"""Code editing and testing agent for ASTRA."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Dict, List

from core import brain
from data import setup as data_setup

data_setup.ensure_directories()


def analyze_repo(path: str | Path) -> Dict[str, List[str]]:
    """Return a file inventory plus a short summary."""
    base = Path(path)
    files = [str(p.relative_to(base)) for p in base.rglob("*") if p.is_file()]
    prompt = (
        "Summarize the purpose of this repository based on file paths:\n"
        + "\n".join(files[:200])
    )
    summary = brain.think(prompt, task_type="analysis")
    return {"files": files, "summary": summary}


def edit_file(path: str | Path, instruction: str) -> str:
    """Rewrite a file using the model following an instruction."""
    target = Path(path)
    original = target.read_text(encoding="utf-8") if target.exists() else ""
    prompt = (
        f"You are ASTRA's code editor. Modify the following file according to the instruction.\n"
        f"Instruction: {instruction}\n\nCurrent file:\n{original}\n\nRewritten file:"
    )
    updated = brain.think(prompt, task_type="code", model="codellama:7b")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(updated, encoding="utf-8")
    return updated


def run_tests(path: str | Path) -> Dict[str, str]:
    """Run pytest and capture the results."""
    base = Path(path)
    completed = subprocess.run(
        ["python", "-m", "pytest"],
        cwd=str(base),
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "returncode": completed.returncode,
    }


def summarize_errors(errors: str) -> str:
    """Explain failures in plain language."""
    prompt = (
        "Explain the following test failures in plain English and propose fixes:\n"
        f"{errors}"
    )
    return brain.think(prompt, task_type="analysis", model="phi3:3.8b")


__all__ = ["analyze_repo", "edit_file", "run_tests", "summarize_errors"]

