"""Project scaffolding + management utilities for large-scale builds."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Dict, Iterable, List, Optional

TEMPLATES_DIR = Path("core/projects/templates")
DEFAULT_ROOT = Path("projects")


class ProjectManager:
    def __init__(self, root: Path | str = DEFAULT_ROOT, templates_dir: Path | str = TEMPLATES_DIR) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.templates_dir = Path(templates_dir)

    # ------------------------------------------------------------------
    def create(self, name: str, template: str = "cli") -> Path:
        target = self.root / name
        if target.exists():
            raise FileExistsError(f"Project '{name}' already exists at {target}")
        source = self.templates_dir / template.lower()
        if not source.exists():
            raise ValueError(f"Unknown template '{template}'. Available: {self.list_templates()}")
        shutil.copytree(source, target)
        (target / ".astraproject.json").write_text(
            json.dumps({"name": name, "template": template}, indent=2),
            encoding="utf-8",
        )
        return target

    def list_templates(self) -> List[str]:
        return sorted(p.name for p in self.templates_dir.iterdir() if p.is_dir())

    # ------------------------------------------------------------------
    def add_dependencies(self, project: str, dependencies: Iterable[str]) -> Path:
        project_path = self._project_path(project)
        deps = list(dependencies)
        if not deps:
            raise ValueError("No dependencies supplied.")
        requirements = project_path / "requirements.txt"
        package_json = project_path / "package.json"
        if requirements.exists():
            self._append_lines(requirements, deps)
            lockfile = project_path / "requirements.lock"
            lockfile.write_text("\n".join(sorted(set(self._read_lines(requirements)))), encoding="utf-8")
            return requirements
        if package_json.exists():
            package_data = json.loads(package_json.read_text(encoding="utf-8"))
            package_data.setdefault("dependencies", {})
            for dep in deps:
                package_data["dependencies"].setdefault(dep, "latest")
            package_json.write_text(json.dumps(package_data, indent=2), encoding="utf-8")
            lockfile = project_path / "package-lock.stub"
            lockfile.write_text(json.dumps(package_data["dependencies"], indent=2), encoding="utf-8")
            return package_json
        raise FileNotFoundError("No dependency manifest found (requirements.txt or package.json).")

    # ------------------------------------------------------------------
    def run_tasks(self, project: str, tasks: Iterable[str]) -> Dict[str, int]:
        project_path = self._project_path(project)
        task_results = {}
        for task in tasks:
            command = self._task_command(project_path, task)
            if not command:
                task_results[task] = 127
                continue
            result = subprocess.run(command, cwd=project_path, shell=True)
            task_results[task] = result.returncode
        return task_results

    def _task_command(self, project_path: Path, task: str) -> Optional[str]:
        package_json = project_path / "package.json"
        python_project = (project_path / "requirements.txt").exists() or any(project_path.glob("*.py"))
        commands = {
            "build": "npm run build" if package_json.exists() else ("python -m build" if python_project else None),
            "test": "npm test" if package_json.exists() else "pytest",
            "lint": "npm run lint" if package_json.exists() else "ruff check .",
            "format": "npm run format" if package_json.exists() and "format" in self._package_scripts(package_json) else "black .",
        }
        return commands.get(task)

    def _package_scripts(self, package_json: Path) -> Dict[str, str]:
        try:
            data = json.loads(package_json.read_text(encoding="utf-8"))
            return data.get("scripts", {})
        except Exception:
            return {}

    # ------------------------------------------------------------------
    def apply_codemod(self, project: str, diff_text: str, *, apply: bool = False) -> Dict[str, str]:
        project_path = self._project_path(project)
        diff_file = project_path / ".astra.codemod.patch"
        diff_file.write_text(diff_text, encoding="utf-8")
        preview_cmd = ["git", "apply", "--stat", str(diff_file)]
        preview = subprocess.run(preview_cmd, cwd=project_path, capture_output=True, text=True)
        result = {"preview": preview.stdout, "stderr": preview.stderr, "applied": "no"}
        if apply and preview.returncode == 0:
            apply_cmd = ["git", "apply", str(diff_file)]
            applied = subprocess.run(apply_cmd, cwd=project_path, capture_output=True, text=True)
            if applied.returncode != 0:
                result["stderr"] += applied.stderr
            else:
                result["applied"] = "yes"
        return result

    # ------------------------------------------------------------------
    def generate_ci(self, project: str, *, python_version: str = "3.11", node_version: str = "20") -> Path:
        project_path = self._project_path(project)
        workflows = project_path / ".github" / "workflows"
        workflows.mkdir(parents=True, exist_ok=True)
        package_json = project_path / "package.json"
        requirements = project_path / "requirements.txt"
        if package_json.exists():
            template = self._node_ci_yaml(node_version)
        elif requirements.exists():
            template = self._python_ci_yaml(python_version)
        else:
            template = self._python_ci_yaml(python_version)
        workflow_path = workflows / "ci.yml"
        workflow_path.write_text(template, encoding="utf-8")
        return workflow_path

    # ------------------------------------------------------------------
    def _python_ci_yaml(self, python_version: str) -> str:
        return f"""name: CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v4
        with:
          python-version: '{python_version}'
      - run: python -m pip install --upgrade pip
      - run: pip install -r requirements.txt
      - run: pytest -q
"""

    def _node_ci_yaml(self, node_version: str) -> str:
        return f"""name: CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v3
        with:
          node-version: '{node_version}'
      - run: npm install
      - run: npm run lint --if-present
      - run: npm test --if-present
      - run: npm run build --if-present
"""

    # ------------------------------------------------------------------
    def _append_lines(self, path: Path, dependencies: Iterable[str]) -> None:
        existing = set(self._read_lines(path))
        with path.open("a", encoding="utf-8") as handle:
            for dep in dependencies:
                if dep not in existing:
                    handle.write(dep + "\n")

    def _read_lines(self, path: Path) -> List[str]:
        if not path.exists():
            return []
        return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def _project_path(self, project: str | Path) -> Path:
        path = Path(project)
        if not path.is_absolute():
            path = self.root / path
        if not path.exists():
            raise FileNotFoundError(f"Project '{project}' not found at {path}")
        return path


PROJECT_MANAGER = ProjectManager()


__all__ = ["ProjectManager", "PROJECT_MANAGER"]
