"""Context manager building prompts from history, memory, and personality."""

from __future__ import annotations

from typing import List

from core import adaptive_memory, vision
from core.personality import load_profile
from ui import astra_db


def build_context(user_input: str) -> str:
    """Combine short-term chats, adaptive memory, and personality summary."""
    recent = astra_db.get_chat_history(limit=5)
    recent_text = "\n".join(f"{item['role']}: {item['message']}" for item in recent)

    try:
        memories = adaptive_memory.query_memory(user_input, top_k=3)
    except Exception:
        memories = []
    memory_text = "\n".join(
        f"- {mem['summary']} (tags: {', '.join(mem.get('metadata', {}).get('tags', []))})"
        for mem in memories
    )

    personality = load_profile().summarize_profile()
    vision_text = vision.get_vision()

    parts: List[str] = ["### Personality\n" + personality]
    if vision_text:
        parts.append("### Vision\n" + vision_text)
    parts.extend(
        [
            "### Recent Chats\n" + (recent_text or "No recent chat history."),
            "### Relevant Memories\n" + (memory_text or "No similar memories found."),
            "### Current Input\n" + user_input,
        ]
    )
    return "\n\n".join(parts)


__all__ = ["build_context"]
