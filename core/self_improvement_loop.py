"""Meta-learning loop that mines reflections for recurring weaknesses."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List

from data import setup as data_setup

from core import policy
from core.innovation_supervisor import InnovationSupervisor
from core.reflection_engine import REFLECTIONS_DIR

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LAB_PROJECTS = ROOT_DIR / "astra_lab" / "projects" / "self_improvement"
STATE_PATH = ROOT_DIR / "data" / "config" / "self_improvement_state.json"


class SelfImprovementLoop:
    """Processes recent reflections and drafts improvement proposals."""

    def __init__(self, reflections_dir: Path | None = None) -> None:
        self.reflections_dir = reflections_dir or REFLECTIONS_DIR
        LAB_PROJECTS.mkdir(parents=True, exist_ok=True)
        self.state = self._load_state()

    def should_run(self, now: datetime | None = None) -> bool:
        if not policy.self_optimization_enabled():
            return False
        now = now or datetime.utcnow()
        last_run_str = self.state.get("last_run")
        if not last_run_str:
            return True
        try:
            last_run = datetime.fromisoformat(last_run_str)
        except ValueError:
            return True
        return now - last_run >= timedelta(days=7)

    def run(self, limit: int = 5, auto_submit: bool = False) -> Path | None:
        reflections = self._load_reflections(limit)
        if not reflections:
            return None
        weaknesses = self._identify_weaknesses(reflections)
        project_dir = self._draft_project(reflections, weaknesses)
        self.state["last_run"] = datetime.utcnow().isoformat()
        self._save_state()
        if auto_submit:
            try:
                supervisor = InnovationSupervisor()
                supervisor.process_proposal(project_dir)
            except Exception:
                pass
        return project_dir

    # ---- helpers --------------------------------------------------------
    def _load_reflections(self, limit: int) -> List[Dict]:
        files = sorted(self.reflections_dir.glob("*.json"), reverse=True)
        reflections: List[Dict] = []
        for file in files[:limit]:
            try:
                reflections.append(json.loads(file.read_text(encoding="utf-8")))
            except json.JSONDecodeError:
                continue
        return reflections

    def _identify_weaknesses(self, reflections: List[Dict]) -> Dict[str, int]:
        weaknesses: Dict[str, int] = {}
        for reflection in reflections:
            for idea in reflection.get("improvement_ideas", []):
                key = idea.lower()
                weaknesses[key] = weaknesses.get(key, 0) + 1
        return weaknesses

    def _draft_project(self, reflections: List[Dict], weaknesses: Dict[str, int]) -> Path:
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        project_dir = LAB_PROJECTS / f"self_improvement_{timestamp}"
        project_dir.mkdir(parents=True, exist_ok=True)
        summary_lines = [
            f"# Self-Improvement Cycle {timestamp}",
            "",
            "## Recent Tasks",
        ]
        for reflection in reflections:
            summary_lines.append(
                f"- {reflection.get('task_id')} ({reflection.get('success_score')}) — {reflection.get('summary')}"
            )
        summary_lines.append("")
        summary_lines.append("## Recurring Weaknesses")
        if weaknesses:
            for idea, count in weaknesses.items():
                summary_lines.append(f"- {idea} ({count}x)")
        else:
            summary_lines.append("- None detected; monitor for future trends.")
        summary_lines.append("")
        summary_lines.append("## Proposed Actions")
        summary_lines.append("- Prioritize clearer planning prompts.")
        summary_lines.append("- Automate validation on critical steps.")
        (project_dir / "plan.md").write_text("\n".join(summary_lines), encoding="utf-8")
        return project_dir

    def _load_state(self) -> Dict[str, str]:
        if STATE_PATH.exists():
            try:
                return json.loads(STATE_PATH.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
        return {}

    def _save_state(self) -> None:
        STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STATE_PATH.write_text(json.dumps(self.state, indent=2), encoding="utf-8")


__all__ = ["SelfImprovementLoop"]
