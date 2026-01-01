"""Manage ASTRA's lab sandbox operations."""

from __future__ import annotations

import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional

from core import test_harness
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LAB_ROOT = ROOT_DIR / "astra_lab"
LOG_PATH = ROOT_DIR / "data" / "logs" / "lab_activity.log"
MANIFEST_PATH = ROOT_DIR / "data" / "config" / "innovation_manifest.json"


class LabManager:
    def __init__(self, manifest_path: Path | None = None) -> None:
        self.manifest = self._load_manifest(manifest_path or MANIFEST_PATH)

    def create_lab_environment(self, project_name: str) -> Path:
        project_dir = LAB_ROOT / "projects" / project_name
        project_dir.mkdir(parents=True, exist_ok=True)
        self._log(f"Created lab environment at {project_dir}")
        return project_dir

    def clone_core_to_lab(self, project_dir: Path) -> None:
        src = ROOT_DIR
        dst = project_dir / "core_snapshot"
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.git*", "astra_lab"))
        self._log(f"Cloned core into {dst}")

    def apply_diff(self, project_dir: Path, diff_text: str) -> Path:
        patch_file = project_dir / "changes.patch"
        patch_file.write_text(diff_text, encoding="utf-8")
        self._log(f"Stored diff at {patch_file}")
        return patch_file

    def run_lab_tests(self, project_dir: Path) -> dict:
        result = test_harness.run_tests(project_dir)
        self._log(f"Ran lab tests at {project_dir} -> {result['returncode']}")
        return result

    def generate_diff_report(self, project_dir: Path) -> Path:
        snapshot = project_dir / "core_snapshot"
        if not snapshot.exists():
            return project_dir / "diff.txt"
        diff = subprocess.run(
            ["git", "-C", str(snapshot), "diff"],
            capture_output=True,
            text=True,
            check=False,
        )
        report = project_dir / "diff.txt"
        report.write_text(diff.stdout or "No diff information.", encoding="utf-8")
        self._log(f"Generated diff report at {report}")
        return report

    def request_approval(self, report_path: Path) -> bool:
        reply = input(f"Review report {report_path}. Approve merge? (y/N): ").strip().lower()
        approved = reply == "y"
        self._log(f"Approval result for {report_path}: {approved}")
        return approved

    def merge_to_core(self, project_dir: Path) -> None:
        snapshot = project_dir / "core_snapshot"
        if not snapshot.exists():
            raise FileNotFoundError("No snapshot to merge from.")
        allowed = self.manifest.get("approved_merge_targets", [])
        for rel_path in allowed:
            src = snapshot / rel_path
            dst = ROOT_DIR / rel_path
            if src.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                if src.is_dir():
                    shutil.copytree(src, dst, dirs_exist_ok=True)
                else:
                    shutil.copy2(src, dst)
                self._log(f"Merged {src} into {dst}")

    def _load_manifest(self, path: Path) -> dict:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
        return {
            "lab_path": "astra_lab/",
            "approved_merge_targets": [],
            "restricted": [],
            "auto_merge_safe": [],
            "require_tests": True,
            "require_human_approval": True,
        }

    def _log(self, message: str) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        LOG_PATH.open("a", encoding="utf-8").write(
            f"[{datetime.utcnow().isoformat()}] {message}\n"
        )


__all__ = ["LabManager"]

