"""Base Agent template for ASTRA sub-agents."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Dict, Optional

from core import brain
from core import context_manager
from core.personality import load_profile
from core.network_bus import publish_sync


class Agent(threading.Thread):
    def __init__(self, agent_id: str, role: str, goal: str, sandbox: Path) -> None:
        super().__init__(daemon=True)
        self.id = agent_id
        self.role = role
        self.goal = goal
        self.status = "idle"
        self.current_task: Optional[str] = None
        self.sandbox = sandbox
        self._stop_flag = threading.Event()

    def run(self) -> None:
        publish_sync("status", self.id, {"msg": f"{self.role} online", "goal": self.goal})
        while not self._stop_flag.is_set():
            self.current_task = self.plan_next_step()
            if not self.current_task:
                self.status = "waiting"
                time.sleep(1)
                continue
            self.status = "working"
            result = self.act()
            publish_sync("results", self.id, {"task": self.current_task, "result": result})
            self.status = "reporting"
            report = self.report(result)
            publish_sync("status", self.id, {"report": report})
            self.status = "idle"
            time.sleep(0.5)

    def stop(self) -> None:
        self._stop_flag.set()

    def plan_next_step(self) -> str:
        prompt = (
            f"You are ASTRA's {self.role}. Given the overall goal '{self.goal}', "
            "describe the next concrete step in one sentence."
        )
        return brain.think(prompt)

    def act(self) -> Dict[str, str]:
        personality = load_profile()
        context = context_manager.build_context(self.goal)
        response = brain.think(
            f"{self.role} executing task: {self.current_task}",
            personality=personality,
            context=context,
        )
        return {"output": response}

    def report(self, result: Dict[str, str]) -> str:
        return json.dumps(
            {"agent": self.id, "role": self.role, "task": self.current_task, "result": result},
            ensure_ascii=False,
        )


__all__ = ["Agent"]

