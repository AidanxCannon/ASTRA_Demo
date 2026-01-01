"""Oversight coordinator handling innovation approvals."""

from __future__ import annotations

import shutil
from pathlib import Path

from core.innovation_reviewer import compile_review_summary
from core.lab_manager import LabManager


class InnovationSupervisor:
    def __init__(self) -> None:
        self.lab_manager = LabManager()

    def process_proposal(self, project_path: Path) -> bool:
        report = compile_review_summary(project_path)
        print(report.read_text(encoding="utf-8"))
        decision = input("[Approve] [Reject] [Iterate]? ").strip().lower()
        if decision.startswith("a"):
            return self._approve(project_path, report)
        if decision.startswith("r"):
            self._reject(project_path)
            return False
        print("Iteration requested; keeping project in lab.")
        return False

    def approve_project(self, project_path: Path) -> bool:
        report = compile_review_summary(project_path)
        return self._approve(project_path, report)

    def reject_project(self, project_path: Path) -> None:
        self._reject(project_path)

    def _approve(self, project_path: Path, report: Path) -> bool:
        if not self.lab_manager.request_approval(report):
            return False
        self.lab_manager.merge_to_core(project_path)
        return True

    def _reject(self, project_path: Path) -> None:
        print(f"Rejecting project {project_path}. Removing lab directory.")
        if project_path.exists():
            shutil.rmtree(project_path)
        self.lab_manager._log(f"Rejected lab project {project_path}")  # type: ignore[attr-defined]


__all__ = ["InnovationSupervisor"]
