"""Researcher agent specialized behavior."""

from __future__ import annotations

from core.agent_template import Agent
from core.knowledge_base import query_documents, summarize_documents


class Agent(Agent):  # type: ignore[misc]
    def plan_next_step(self) -> str:
        return f"Research supporting info for '{self.goal}' and summarize sources."

    def act(self):
        docs = query_documents(self.goal)
        summary = summarize_documents(docs) if docs else "No local documents located."
        return {"summary": summary, "sources": [doc["path"] for doc in docs[:5]]}
