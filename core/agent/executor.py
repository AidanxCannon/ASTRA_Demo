"""Step executor that routes tool invocations via the shared registry."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Callable, Optional

from core import state_bus
from core.tools import ToolRegistry
from core.tools.fs import FileSystemTool
from core.tools.git import GitTool
from core.tools.http import HTTPTool
from core.tools.python_runner import PythonRunnerTool
from core.tools.shell import ShellTool
from core.tools.web import WebTool

from .types import Evidence, Step, Task


def _default_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(ShellTool())
    registry.register(HTTPTool())
    registry.register(WebTool())
    registry.register(FileSystemTool(allow_writes=True))
    registry.register(GitTool())
    registry.register(PythonRunnerTool())
    return registry


class ExecutionManager:
    """Resolves requested tools and captures execution metadata."""

    def __init__(self, registry: Optional[ToolRegistry] = None, artifact_root: str | Path = "data/autonomy") -> None:
        self.registry = registry or _default_registry()
        self.artifact_root = Path(artifact_root)
        self.artifact_root.mkdir(parents=True, exist_ok=True)

    def execute(self, task: Task, step: Step, *, log_callback: Optional[Callable[[str], None]] = None) -> Evidence:
        tool = self.registry.get(step.tool)
        step.attempts += 1
        state_bus.publish(
            "status",
            {
                "kind": "autonomy_step",
                "task_id": task.id,
                "step_id": step.id,
                "status": "running",
                "goal": step.goal,
                "attempts": step.attempts,
            },
        )
        result = tool.run(step.inputs)
        if log_callback:
            for entry in result.logs:
                log_callback(entry)
        state_bus.publish(
            "status",
            {
                "kind": "autonomy_step",
                "task_id": task.id,
                "step_id": step.id,
                "status": "complete" if result.ok else "error",
                "stdout": (result.data or {}).get("stdout") if isinstance(result.data, dict) else "",
                "stderr": (result.data or {}).get("stderr") if isinstance(result.data, dict) else "",
            },
        )
        return Evidence(
            step_id=step.id,
            ok=result.ok,
            data=result.data,
            logs=result.logs,
            artifacts=self._archive_artifacts(task, step, result.artifacts),
        )

    def _archive_artifacts(self, task: Task, step: Step, artifact_paths: list[str]) -> list[str]:
        archived: list[str] = []
        if not artifact_paths:
            return archived
        step_dir = self.artifact_root / task.id / "artifacts" / step.id
        step_dir.mkdir(parents=True, exist_ok=True)
        for artifact in artifact_paths:
            src = Path(artifact)
            if not src.exists():
                continue
            dest = step_dir / src.name
            try:
                if src.is_dir():
                    if dest.exists():
                        shutil.rmtree(dest)
                    shutil.copytree(src, dest)
                else:
                    shutil.copy2(src, dest)
                archived.append(str(dest))
            except OSError:
                continue
        return archived


__all__ = ["ExecutionManager"]
