"""Persistent long-term memory engine for ASTRA."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import json
import os
import re
from typing import Any, List, Dict, Optional


@dataclass(slots=True)
class MemoryEntry:
    text: str
    source: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "text": self.text,
            "source": self.source,
            "timestamp": self.timestamp,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "MemoryEntry":
        if not isinstance(payload, dict):
            raise ValueError("Memory payload must be a dict.")
        text = (payload.get("text") or payload.get("summary") or "").strip()
        if not text:
            raise ValueError("Memory payload missing text.")
        source = payload.get("source") or payload.get("chat_id")
        timestamp = payload.get("timestamp") or payload.get("created_at")
        if not timestamp:
            timestamp = datetime.utcnow().isoformat()
        tags = payload.get("tags") or []
        if isinstance(tags, str):
            tags = [tags]
        elif not isinstance(tags, list):
            tags = [str(tags)]
        return cls(text=text, source=source, timestamp=timestamp, tags=list(tags))


class MemoryEngine:
    """Stores durable user/context memories with lightweight recall."""

    def __init__(self, path: str | os.PathLike[str] = "data/memory.json", max_entries: int = 500) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.max_entries = max_entries
        self.memory: List[MemoryEntry] = []
        self._load()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def _load(self) -> None:
        if not self.path.exists():
            self._persist()
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            raw = []
        if not isinstance(raw, list):
            raw = []
        entries: List[MemoryEntry] = []
        needs_rewrite = False
        for payload in raw:
            try:
                entry = MemoryEntry.from_dict(payload)
            except ValueError:
                needs_rewrite = True
                continue
            entries.append(entry)
            if not isinstance(payload, dict) or payload != entry.to_dict():
                needs_rewrite = True
        self.memory = entries
        if needs_rewrite:
            self._persist()

    def reload(self) -> None:
        self._load()

    def _persist(self) -> None:
        serialized = [entry.to_dict() for entry in self.memory[-self.max_entries :]]
        self.path.write_text(json.dumps(serialized, indent=2, ensure_ascii=False), encoding="utf-8")

    def save(self) -> None:
        self._persist()

    # ------------------------------------------------------------------
    # Memory operations
    # ------------------------------------------------------------------
    def add_memory(self, text: str, source_chat_id: str | None = None, tags: Optional[List[str]] = None) -> MemoryEntry:
        cleaned = re.sub(r"\s+", " ", (text or "").strip())
        if not cleaned:
            raise ValueError("Cannot store empty memory.")
        entry = MemoryEntry(text=cleaned, source=source_chat_id, tags=tags or [])
        self.memory.append(entry)
        self._persist()
        return entry

    def clear(self) -> None:
        self.memory = []
        self._persist()

    def recent(self, limit: int = 5) -> List[MemoryEntry]:
        return list(self.memory[-limit:])

    def export(self, output_path: str | os.PathLike[str]) -> Path:
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps([entry.to_dict() for entry in self.memory], indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return output

    # ------------------------------------------------------------------
    # Recall + summarization
    # ------------------------------------------------------------------
    def recall(self, query: str = "", max_results: int = 3) -> List[str]:
        if not self.memory:
            return []
        if not query:
            return [entry.text for entry in self.memory[-max_results:]]
        words = [word.lower() for word in query.split() if word]
        if not words:
            return [entry.text for entry in self.memory[-max_results:]]
        matches: List[MemoryEntry] = []
        for entry in reversed(self.memory):
            text = entry.text.lower()
            if any(word in text for word in words):
                matches.append(entry)
            if len(matches) >= max_results:
                break
        return [entry.text for entry in matches]

    def summarize_chat(self, chat_data: Dict[str, object], window: int = 10) -> Optional[str]:
        if not chat_data:
            return None
        messages: List[Dict[str, str]] = list(chat_data.get("messages", []))  # type: ignore[arg-type]
        if not messages:
            return None
        snippet_messages = messages[-window:]
        combined = " ".join(msg.get("content", "") for msg in snippet_messages)
        summary = re.sub(r"\s+", " ", combined).strip()
        if not summary:
            return None
        summary = summary[:500]
        self.add_memory(summary, source_chat_id=str(chat_data.get("id")))
        return summary


MEMORY_ENGINE = MemoryEngine()

__all__ = ["MemoryEngine", "MEMORY_ENGINE", "MemoryEntry"]
