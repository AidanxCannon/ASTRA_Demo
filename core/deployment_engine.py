"""Package and deployment utilities."""

from __future__ import annotations

import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT_DIR / "data" / "logs" / "deployments.log"


class DeploymentEngine:
    def __init__(self) -> None:
        self.project_path: Path | None = None

    def prepare_environment(self, project_path: Path) -> None:
        self.project_path = project_path
        (project_path / "build").mkdir(exist_ok=True)
        self._log(f"Prepared environment at {project_path}")

    def build_artifacts(self, project_type: str) -> Path:
        if not self.project_path:
            raise ValueError("No project prepared.")
        build_dir = self.project_path / "build"
        artifact = build_dir / f"{self.project_path.name}.{project_type}.txt"
        artifact.write_text(f"Artifact placeholder for {project_type}", encoding="utf-8")
        self._log(f"Built artifact {artifact}")
        return artifact

    def run_deployment(self, target: str) -> str:
        if target not in {"local", "docker", "zip"}:
            raise ValueError("Unsupported deployment target.")
        self._log(f"Deployment executed for target {target}")
        return f"Deployment simulated for {target}"

    def rollback(self) -> None:
        self._log("Rollback triggered. Manual restore may be required.")

    def _log(self, message: str) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        LOG_PATH.open("a", encoding="utf-8").write(
            f"[{datetime.utcnow().isoformat()}] {message}\n"
        )


DEPLOYMENT_ENGINE = DeploymentEngine()


__all__ = ["DeploymentEngine", "DEPLOYMENT_ENGINE"]
