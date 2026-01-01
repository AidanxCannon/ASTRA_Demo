"""Integration test covering the full dry-run workflow."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import os

from core import adaptive_memory, audit_logger, controller
from core.dryrun_reporter import DryRunReporter
from core.reflection_engine import ReflectionEngine
from data import setup as data_setup


def test_end_to_end_dryrun():
    data_setup.ensure_directories()
    os.environ["SIMULATION_MODE"] = "1"
    if audit_logger.AUDIT_LOG_PATH.exists():
        audit_logger.AUDIT_LOG_PATH.unlink()
        audit_logger.LOGGER = audit_logger.AuditLogger()
    previous_mode = controller.SIMULATION_MODE
    controller.SIMULATION_MODE = True
    task_id = f"dryrun-{uuid.uuid4().hex[:6]}"
    try:
        plan = controller.handle_goal("simulate writing a simple Python hello world script", task_id=task_id)
    finally:
        controller.SIMULATION_MODE = previous_mode

    assert plan, "Controller should return the executed plan."

    trace_path = Path("data/logs/trace") / f"{task_id}.jsonl"
    assert trace_path.exists() and trace_path.read_text(encoding="utf-8").strip()

    reflections_dir = Path("data/reflections")
    reflection_path = reflections_dir / f"{task_id}.json"
    assert reflection_path.exists(), "Reflection JSON should be saved."
    reflection = json.loads(reflection_path.read_text(encoding="utf-8"))
    assert "complete" in reflection.get("summary", "").lower()
    assert audit_logger.verify_chain() is True

    # Ensure adaptive memory persisted something (fallback or vector DB).
    if not adaptive_memory.HAS_CHROMA:
        assert adaptive_memory.FALLBACK_PATH.exists()
    else:
        assert any(adaptive_memory.STORE_PATH.iterdir())

    # Emit summary to console for human review.
    print(reflection.get("summary", ""))

    reporter = DryRunReporter()
    report_path = reporter.generate([task_id])
    assert report_path.exists()

    # Surface final reflection text for pytest -s runs.
    engine = ReflectionEngine()
    latest = engine.load_reflection(task_id)
    assert latest is not None
