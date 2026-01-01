"""Unified test harness for ASTRA lab workflows."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Dict, List


def discover_tests(base_path: str | Path) -> List[str]:
    base = Path(base_path)
    patterns = ["tests", "test", "spec"]
    return [str(p) for p in base.rglob("test_*.py")] + [
        str(p / "") for p in base.iterdir() if p.is_dir() and p.name.lower() in patterns
    ]


def run_tests(base_path: str | Path) -> Dict[str, str | int]:
    base = Path(base_path)
    cmd = ["python", "-m", "pytest"]
    completed = subprocess.run(
        cmd,
        cwd=str(base),
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def summarize_results(result: Dict[str, str | int]) -> str:
    if result["returncode"] == 0:
        return "All tests passed."
    return f"Tests failed with code {result['returncode']}."


__all__ = ["discover_tests", "run_tests", "summarize_results"]

