"""Resource allocator ensuring agent concurrency stays within limits."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Set

import psutil  # type: ignore

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT_DIR / "data" / "config" / "resource_limits.json"


class ResourceAllocator:
    def __init__(self) -> None:
        self.config = self._load_config()
        self.active_agents: Set[str] = set()

    def check_resources(self) -> bool:
        cpu = psutil.cpu_percent(interval=0.1)
        ram = psutil.virtual_memory().used / (1024 * 1024)
        if cpu > self.config["cpu_threshold"]:
            return False
        if ram > self.config["ram_threshold_mb"]:
            return False
        if len(self.active_agents) >= self.config["max_agents"]:
            return False
        return True

    def allocate(self, agent_id: str) -> bool:
        if not self.check_resources():
            return False
        self.active_agents.add(agent_id)
        return True

    def release(self, agent_id: str) -> None:
        self.active_agents.discard(agent_id)

    def _load_config(self) -> Dict[str, float]:
        if CONFIG_PATH.exists():
            try:
                return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
        return {
            "max_agents": 2,
            "cpu_threshold": 75,
            "ram_threshold_mb": 8000,
            "auto_pause_on_high_load": True,
        }


ALLOCATOR = ResourceAllocator()


__all__ = ["ResourceAllocator", "ALLOCATOR"]

