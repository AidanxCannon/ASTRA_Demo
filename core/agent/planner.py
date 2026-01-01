"""Heuristic planner that decomposes a task spec into structured steps."""

from __future__ import annotations

import re
from typing import List

from .types import Plan, Step, Task, _gen_id


def plan_task(task: Task) -> Plan:
    """Generate a lightweight plan for the supplied task."""
    normalized = task.spec.lower()
    steps: List[Step] = []

    # Step 1: establish context.
    steps.append(
        Step(
            id=_gen_id("step"),
            goal="Understand the current repository context",
            tool="shell",
            inputs={
                "command": "git status -sb",
                "cwd": task.metadata.get("workspace"),
            },
            success_criteria="Repository status captured without errors.",
            order=len(steps),
        )
    )

    # Step 2: implement change.
    tool_choice = "python_runner" if "script" in normalized or "python" in normalized else "shell"
    impl_command = _implementation_command(task.spec, tool_choice)
    steps.append(
        Step(
            id=_gen_id("step"),
            goal=f"Implement task: {task.spec}",
            tool=tool_choice,
            inputs=impl_command,
            success_criteria="Core code modifications applied without runtime errors.",
            order=len(steps),
        )
    )

    # Step 3: run validations.
    checks: List[str] = []
    if re.search(r"\btest\b", normalized):
        checks.append("pytest -q")
    if re.search(r"\blint\b|\bformat\b", normalized):
        checks.append("ruff check .")
    if not checks:
        checks.append("pytest -q || python -m compileall .")

    steps.append(
        Step(
            id=_gen_id("step"),
            goal="Run validations (tests/lints/build)",
            tool="shell",
            inputs={
                "command": " && ".join(checks),
                "cwd": task.metadata.get("workspace"),
                "verification": [{"tool": "shell", "inputs": {"command": cmd, "cwd": task.metadata.get("workspace")}} for cmd in checks],
            },
            success_criteria="Validation commands exit successfully.",
            order=len(steps),
        )
    )

    return Plan(task=task, steps=steps)


def _implementation_command(spec: str, tool: str) -> dict:
    if tool == "python_runner":
        return {
            "action": "run",
            "code": f"print('TODO: implement task -> {spec}')",
        }
    return {
        "command": f"echo \"ASTRA placeholder: {spec}\"",
    }


__all__ = ["plan_task"]
