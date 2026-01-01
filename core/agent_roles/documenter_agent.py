"""Documenter agent generating user-facing docs."""

from __future__ import annotations

from pathlib import Path

from core.agent_template import Agent
from core import brain


class Agent(Agent):  # type: ignore[misc]
    def act(self):
        doc_prompt = (
            f"Create concise documentation outlining progress for goal '{self.goal}'. "
            "Include setup steps and key features."
        )
        doc = brain.think(doc_prompt, task_type="analysis", model="llama3:8b")
        doc_path = Path(self.sandbox) / "DOC.md"
        doc_path.write_text(doc, encoding="utf-8")
        return {"doc": str(doc_path), "preview": doc[:200]}
