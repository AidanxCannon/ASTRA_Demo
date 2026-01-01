"""Automated review pipeline for lab projects."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Dict

from core.lab_manager import LabManager
from core import test_harness

LAB_MANAGER = LabManager()
ROOT_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = ROOT_DIR / "astra_lab" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def static_analysis(project_path: Path) -> Dict[str, str]:
    command = ["flake8", "."]
    proc = subprocess.run(command, cwd=str(project_path), capture_output=True, text=True, check=False)
    return {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}


def dependency_check(project_path: Path) -> Dict[str, list]:
    req = project_path / "requirements.txt"
    if not req.exists():
        return {"new_dependencies": []}
    dependencies = [line.strip() for line in req.read_text(encoding="utf-8").splitlines() if line.strip()]
    allowlist = {"requests", "flask", "pytest"}
    new = [dep for dep in dependencies if dep.split("==")[0] not in allowlist]
    return {"new_dependencies": new}


def test_run(project_path: Path) -> Dict[str, str | int]:
    return test_harness.run_tests(project_path)


def safety_audit(project_path: Path) -> Dict[str, bool]:
    suspicious = False
    dangerous = ("rm -rf", "format c:", "shutdown")
    for file in project_path.rglob("*.py"):
        text = file.read_text(encoding="utf-8", errors="ignore").lower()
        if any(token in text for token in dangerous):
            suspicious = True
            break
    return {"suspicious_patterns": suspicious}


def compile_review_summary(project_path: Path) -> Path:
    summary = {
        "static_analysis": static_analysis(project_path),
        "dependency_check": dependency_check(project_path),
        "tests": test_run(project_path),
        "safety": safety_audit(project_path),
    }
    report_path = REPORTS_DIR / f"{project_path.name}_review.json"
    report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return report_path


__all__ = ["static_analysis", "dependency_check", "test_run", "safety_audit", "compile_review_summary"]

