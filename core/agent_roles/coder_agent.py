"""Coder agent for implementing features."""

from __future__ import annotations

from pathlib import Path

from core.agent_template import Agent
from core import brain


class Agent(Agent):  # type: ignore[misc]
    def act(self):
        file_name = f"{self.sandbox}/generated_{self.role}.py"
        code_prompt = (
            f"Write Python code that advances the goal '{self.goal}'. "
            "Keep it modular and include TODO comments."
        )
        code = brain.think(code_prompt, task_type="code", model="codellama:7b")
        Path(file_name).write_text(code, encoding="utf-8")
        return {"file": file_name, "preview": code[:200]}
