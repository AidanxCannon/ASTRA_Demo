"""Tester agent for executing test harness."""

from __future__ import annotations

from core.agent_template import Agent
from core import test_harness


class Agent(Agent):  # type: ignore[misc]
    def act(self):
        result = test_harness.run_tests(self.sandbox)
        summary = test_harness.summarize_results(result)
        return {"summary": summary, "stdout": result["stdout"], "stderr": result["stderr"]}
