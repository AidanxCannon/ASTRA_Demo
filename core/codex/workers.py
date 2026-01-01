"""Async workers for applying codex patches and running golden tests."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Dict, List

from .patcher import FilePatch, Patcher
from .golden import GOLDEN_GENERATOR


def apply_patches_worker(task_id: str, prompt: str, *, patches: List[Dict[str, str]], run_tests: bool = True, task_type: str = "codex_apply"):
    patch_objects = [FilePatch.from_dict(p) for p in patches]
    patcher = Patcher()
    result = patcher.apply(patch_objects)
    created_tests: List[str] = []
    test_output: str = ""
    test_status = "skipped"

    applied_paths: List[str] = []
    if result["applied"]:
        paths = [entry["path"] for entry in result["applied"]]
        applied_paths = paths
        created = GOLDEN_GENERATOR.ensure(paths)
        created_tests = [path.as_posix() for path in created]
        if run_tests:
            test_status, test_output = _run_pytest()
            if test_status != "passed":
                _revert_files(paths)
                result["rollback"] = paths
                result["rollback_reason"] = "Golden tests failed."
    payload = {
        "task_id": task_id,
        "patch_result": result,
        "golden_tests": created_tests,
        "tests": {"status": test_status, "output": test_output},
    }
    return payload


def _run_pytest() -> tuple[str, str]:
    if not Path("tests").exists():
        return "skipped", "No tests directory."
    proc = subprocess.run(
        ["python", "-m", "pytest", "tests/golden"],
        capture_output=True,
        text=True,
    )
    status = "passed" if proc.returncode == 0 else "failed"
    return status, proc.stdout + proc.stderr


def _revert_files(paths: List[str]) -> None:
    for path in paths:
        subprocess.run(["git", "checkout", "--", path], capture_output=True)


__all__ = ["apply_patches_worker"]
