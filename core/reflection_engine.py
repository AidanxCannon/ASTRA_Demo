"""Post-task reflection utilities."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Sequence

from data import setup as data_setup

from core import audit_logger, metrics

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
TRACE_DIR = ROOT_DIR / "data" / "logs" / "trace"
REFLECTIONS_DIR = ROOT_DIR / "data" / "reflections"
REFLECTIONS_DIR.mkdir(parents=True, exist_ok=True)


class ReflectionEngine:
    """Generates narrative reflections backed by trace metrics."""

    def __init__(self, trace_dir: Path | None = None, reflections_dir: Path | None = None) -> None:
        self.trace_dir = trace_dir or TRACE_DIR
        self.reflections_dir = reflections_dir or REFLECTIONS_DIR
        self._last_reflection: Dict | None = None

    # ---- high-level API -------------------------------------------------
    def summarize_trace(self, task_id: str) -> str:
        entries = self._load_trace(task_id)
        action_total = metrics.count_actions(entries)
        duration = metrics.total_duration(entries)
        minutes = duration / 60 if duration else 0
        summary = (
            f"Task {task_id} complete with {action_total} actions "
            f"over {minutes:.1f} minutes."
        )
        return summary

    def evaluate_success(self, trace_entries: Sequence[Dict]) -> float:
        return metrics.success_ratio(trace_entries)

    def generate_reflection(self, task_id: str, goal: str | None = None) -> Dict[str, object]:
        entries = self._load_trace(task_id)
        summary = self.summarize_trace(task_id)
        score = self.evaluate_success(entries)
        improvements = self._derive_improvements(entries, score)
        reflection = {
            "task_id": task_id,
            "goal": goal,
            "summary": summary,
            "success_score": round(score, 2),
            "improvement_ideas": improvements,
            "metrics": {
                "actions": metrics.count_actions(entries),
                "avg_thought_length": round(metrics.avg_thought_length(entries), 2),
                "duration_seconds": round(metrics.total_duration(entries), 2),
                "success_ratio": round(score, 2),
            },
            "audit_chain_valid": audit_logger.verify_chain(),
            "timestamp": datetime.utcnow().isoformat(),
        }
        self._last_reflection = reflection
        return reflection

    def store_reflection(self, task_id: str, reflection: Dict | None = None) -> Path:
        data = reflection or self._last_reflection
        if data is None:
            raise ValueError("No reflection to store. Call generate_reflection first.")
        path = self.reflections_dir / f"{task_id}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return path

    # ---- helpers --------------------------------------------------------
    def list_reflections(self, limit: int = 50) -> List[Dict]:
        files = sorted(self.reflections_dir.glob("*.json"), reverse=True)
        reflections: List[Dict] = []
        for file in files[:limit]:
            try:
                reflections.append(json.loads(file.read_text(encoding="utf-8")))
            except json.JSONDecodeError:
                continue
        reflections.sort(key=lambda item: item.get("timestamp", ""), reverse=True)
        return reflections[:limit]

    def load_reflection(self, task_id: str) -> Dict | None:
        path = self.reflections_dir / f"{task_id}.json"
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None

    def _load_trace(self, task_id: str) -> List[Dict]:
        path = self.trace_dir / f"{task_id}.jsonl"
        entries: List[Dict] = []
        if not path.exists():
            return entries
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return entries

    def _derive_improvements(self, entries: Sequence[Dict], score: float) -> List[str]:
        ideas: List[str] = []
        if score < 0.9:
            ideas.append("Tighten validation steps to improve success consistency.")
        if metrics.avg_thought_length(entries) < 40:
            ideas.append("Expand internal reasoning to capture more justification.")
        if metrics.total_duration(entries) > 600:
            ideas.append("Streamline workflow to reduce total execution time.")
        if not ideas:
            ideas.append("Maintain current approach but continue monitoring efficiency.")
        return ideas


__all__ = ["ReflectionEngine", "REFLECTIONS_DIR"]
