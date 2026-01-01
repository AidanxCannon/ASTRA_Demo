"""Innovation engine that coordinates creative problem solving."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from core import adaptive_memory, brain
from core.ethics_filter import assess_idea_risk, require_manual_override_if_flagged
from core.knowledge_base import query_documents, summarize_documents
from core.skills import get_library
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LAB_DIR = ROOT_DIR / "astra_lab" / "projects"
LOG_PATH = ROOT_DIR / "data" / "logs" / "innovation_engine.log"


class InnovationEngine:
    """Coordinates knowledge gathering, architecture proposals, and initial lab drafts."""

    def __init__(self) -> None:
        self.library = get_library()

    def run(self, goal: str) -> Dict[str, str]:
        knowledge = self.gather_knowledge(goal)
        architecture = self.propose_architecture(goal, knowledge)
        project_path = self.synthesize_code(goal, architecture)
        design_path = self.write_design_doc(goal, architecture, project_path)
        self._log(goal, knowledge, architecture, project_path, design_path)
        return {
            "project_path": str(project_path),
            "design_doc": str(design_path),
            "architecture": architecture,
        }

    def gather_knowledge(self, goal: str) -> Dict[str, List[str]]:
        knowledge: Dict[str, List[str]] = {"memories": [], "skills": [], "documents": []}
        try:
            memories = adaptive_memory.query_memory(goal, top_k=3)
            knowledge["memories"] = [item["summary"] for item in memories]
        except Exception:
            pass

        knowledge["skills"] = [
            skill.name
            for skill in self.library.find_by_trigger(goal)
        ]

        docs = query_documents(goal)
        if docs:
            knowledge["documents"] = [doc["path"] for doc in docs]
            knowledge["documents_summary"] = summarize_documents(docs)
        return knowledge

    def propose_architecture(self, goal: str, knowledge: Dict[str, List[str]]) -> str:
        prompt = (
            "Design a system to accomplish the goal. Use numbered sections for components.\n"
            f"Goal: {goal}\nRelated knowledge:\n{json.dumps(knowledge, indent=2)}"
        )
        architecture = brain.think(prompt, task_type="planning", model="llama3:8b")
        risk = assess_idea_risk(architecture)
        require_manual_override_if_flagged(risk)
        return architecture

    def synthesize_code(self, goal: str, architecture: str) -> Path:
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", goal.lower()).strip("_") or "innovation_project"
        project_dir = LAB_DIR / slug
        project_dir.mkdir(parents=True, exist_ok=True)
        readme = project_dir / "README.md"
        code_path = project_dir / "prototype.py"
        readme.write_text(f"# {goal}\n\n{architecture}\n", encoding="utf-8")
        code_prompt = (
            f"Generate starter Python scaffolding for the following design:\n{architecture}\n"
            "Use well-structured functions and TODO markers."
        )
        code = brain.think(code_prompt, task_type="code", model="codellama:7b")
        code_path.write_text(code, encoding="utf-8")
        return project_dir

    def write_design_doc(self, goal: str, architecture: str, project_path: Path) -> Path:
        doc = project_path / "report.md"
        prompt = (
            "Create a design report with sections: Intent, Architecture, Safety Notes."
            f"\nGoal: {goal}\nArchitecture:\n{architecture}"
        )
        report = brain.think(prompt, task_type="analysis", model="llama3:8b")
        doc.write_text(report, encoding="utf-8")
        return doc

    def _log(self, goal: str, knowledge: Dict, architecture: str, project_path: Path, design_path: Path) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "goal": goal,
            "knowledge": knowledge,
            "architecture": architecture,
            "project_path": str(project_path),
            "design_doc": str(design_path),
        }
        with LOG_PATH.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


__all__ = ["InnovationEngine"]

