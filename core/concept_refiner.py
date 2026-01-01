"""Iterative design refinements for innovation docs."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from core import brain
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LAB_DIR = ROOT_DIR / "astra_lab" / "projects"


def critique_design(design_doc: str) -> str:
    prompt = (
        "Provide a concise critique of the following design. Highlight risks, unclear sections, "
        "and improvement opportunities.\n" + design_doc
    )
    return brain.think(prompt, task_type="analysis", model="llama3:8b")


def apply_refinements(design_doc: str, critique: str) -> str:
    prompt = (
        "You are ASTRA's design refiner. Apply the critique to improve the design without losing intent."
        f"\nCurrent design:\n{design_doc}\nCritique:\n{critique}\nRefined design:"
    )
    return brain.think(prompt, task_type="analysis", model="llama3:8b")


def version_control_refinement(project: str, new_version: str) -> Path:
    project_dir = LAB_DIR / project / "revisions"
    project_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    path = project_dir / f"design_{timestamp}.md"
    path.write_text(new_version, encoding="utf-8")
    return path


__all__ = ["critique_design", "apply_refinements", "version_control_refinement"]

