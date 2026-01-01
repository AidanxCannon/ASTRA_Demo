"""Manager for spawning and coordinating ASTRA sub-agents."""

from __future__ import annotations

import importlib
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

from core.agent_template import Agent
from core.network_bus import publish_sync
from core.resource_allocator import ALLOCATOR
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
AGENTS_DIR = ROOT_DIR / "agents"
LOG_PATH = ROOT_DIR / "data" / "logs" / "agents.log"

ROLE_MODULES = {
    "researcher": "core.agent_roles.researcher_agent",
    "coder": "core.agent_roles.coder_agent",
    "tester": "core.agent_roles.tester_agent",
    "documenter": "core.agent_roles.documenter_agent",
}


class AgentManager:
    def __init__(self) -> None:
        self.agents: Dict[str, Agent] = {}

    def spawn_agent(self, role: str, goal: str) -> Optional[str]:
        agent_id = f"{role}-{uuid.uuid4().hex[:6]}"
        if not ALLOCATOR.allocate(agent_id):
            publish_sync("errors", "manager", {"msg": "Resource limits reached"})
            return None
        sandbox = AGENTS_DIR / agent_id
        sandbox.mkdir(parents=True, exist_ok=True)
        agent_cls = self._load_agent_class(role)
        agent = agent_cls(agent_id, role, goal, sandbox)
        agent.start()
        self.agents[agent_id] = agent
        self._log(f"Spawned agent {agent_id} for goal '{goal}'")
        return agent_id

    def send_message(self, agent_id: str, message: str) -> None:
        publish_sync("requests", agent_id, {"message": message})

    def collect_reports(self) -> Dict[str, str]:
        return {agent_id: agent.status for agent_id, agent in self.agents.items()}

    def terminate_agent(self, agent_id: str) -> None:
        agent = self.agents.get(agent_id)
        if not agent:
            return
        agent.stop()
        agent.join(timeout=1)
        ALLOCATOR.release(agent_id)
        self.agents.pop(agent_id, None)
        self._log(f"Terminated agent {agent_id}")

    def _load_agent_class(self, role: str):
        module_name = ROLE_MODULES.get(role.lower())
        if not module_name:
            return Agent
        module = importlib.import_module(module_name)
        return getattr(module, "Agent", Agent)

    def _log(self, message: str) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        LOG_PATH.open("a", encoding="utf-8").write(
            f"[{datetime.utcnow().isoformat()}] {message}\n"
        )


AGENT_MANAGER = AgentManager()


__all__ = ["AgentManager", "AGENT_MANAGER"]

