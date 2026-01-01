"""Generates HTML reports summarizing dry-run sessions."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Iterable, List

from data import setup as data_setup

from core import audit_logger
from core.reflection_engine import ReflectionEngine

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = ROOT_DIR / "data" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


class DryRunReporter:
    """Aggregates audit checks, metrics, and reflections into an HTML report."""

    def __init__(self, reflections=None, reports_dir: Path | None = None) -> None:
        self.engine = reflections or ReflectionEngine()
        self.reports_dir = reports_dir or REPORTS_DIR

    def generate(self, task_ids: Iterable[str]) -> Path:
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        report_path = self.reports_dir / f"dryrun_{timestamp}.html"
        reflection_cards = self._render_reflections(task_ids)
        audit_status = "PASS" if audit_logger.verify_chain() else "FAIL"
        html = f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>ASTRA Dry-Run Report</title>
    <style>
      body {{ font-family: Arial, sans-serif; background: #0b0b17; color: #f4f4ff; padding: 24px; }}
      h1 {{ color: #c792ea; }}
      .card {{ border: 1px solid #2d2d55; padding: 16px; margin-bottom: 12px; border-radius: 8px; background: #15152a; }}
      .meta {{ font-size: 0.9em; color: #8f93a2; }}
      .success {{ color: #7ed491; font-weight: bold; }}
    </style>
  </head>
  <body>
    <h1>Dry-Run Report – {timestamp}</h1>
    <p>Audit Chain: <span class="success">{audit_status}</span></p>
    {''.join(reflection_cards) or '<p>No reflections captured.</p>'}
  </body>
</html>"""
        report_path.write_text(html, encoding="utf-8")
        return report_path

    # ---- helpers --------------------------------------------------------
    def _render_reflections(self, task_ids: Iterable[str]) -> List[str]:
        cards: List[str] = []
        for task_id in task_ids:
            reflection = self.engine.load_reflection(task_id)
            if not reflection:
                continue
            ideas = reflection.get("improvement_ideas", [])
            idea_list = "<br>".join(ideas) if ideas else "None logged."
            cards.append(
                f"""
                <div class="card">
                  <h2>{reflection.get('goal') or task_id}</h2>
                  <div class="meta">Task ID: {task_id} | Success Score: {reflection.get('success_score')}</div>
                  <p>{reflection.get('summary')}</p>
                  <strong>Improvements:</strong>
                  <p>{idea_list}</p>
                </div>
                """
            )
        return cards


__all__ = ["DryRunReporter"]
