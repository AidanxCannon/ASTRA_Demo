"""Hybrid persistent memory with fact store + session summaries."""

from __future__ import annotations

import json
import sqlite3
import textwrap
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from data import setup as data_setup

data_setup.ensure_directories()


def _utcnow() -> datetime:
    return datetime.utcnow()


def _clip(text: str, width: int = 220) -> str:
    return textwrap.shorten(" ".join(text.split()), width=width, placeholder="…")


class Memory:
    """Unified interface around facts.jsonl + sessions.db."""

    def __init__(self, data_dir: str | Path = "data") -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.facts_path = self.data_dir / "facts.jsonl"
        self.sessions_db = self.data_dir / "sessions.db"
        self._init_db()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def add_fact(
        self,
        key: str,
        value: str,
        source: str,
        confidence: float = 0.6,
        ttl_days: Optional[int] = 30,
    ) -> Dict[str, Any]:
        """Persist or update a fact with optional expiry."""
        if not key or not value:
            raise ValueError("key and value are required.")
        record = {
            "id": uuid.uuid4().hex,
            "key": key.strip(),
            "value": value.strip(),
            "source": (source or "unknown").strip(),
            "confidence": max(0.0, min(confidence, 1.0)),
            "created_at": _utcnow().isoformat(),
            "ttl_days": ttl_days,
        }
        if ttl_days is not None:
            record["expires_at"] = (_utcnow() + timedelta(days=ttl_days)).isoformat()
        records = self._load_facts(include_expired=True)
        records = [entry for entry in records if entry.get("key", "").lower() != key.lower()]
        records.append(record)
        self._persist_facts(records)
        return record

    def recall(self, query: str, k: int = 5) -> Dict[str, List[Dict[str, Any]]]:
        """Return ranked facts + related session summaries."""
        terms = self._tokenize(query)
        facts = self._rank_facts(terms, k)
        sessions = self._rank_sessions(terms, k)
        return {"facts": facts, "sessions": sessions}

    def store_session_summary(
        self,
        chat_id: str,
        messages: Sequence[Dict[str, Any]] | None = None,
        summary: Optional[str] = None,
    ) -> Optional[str]:
        """Summarize chat and persist into sqlite."""
        if not chat_id:
            return None
        summary_text = summary or self._summarize_messages(messages or [])
        if not summary_text:
            return None
        with self._db() as conn:
            conn.execute(
                """
                INSERT INTO sessions (chat_id, summary, embedding, updated_at)
                VALUES (?, ?, NULL, ?)
                ON CONFLICT(chat_id)
                DO UPDATE SET summary=excluded.summary, updated_at=excluded.updated_at
                """,
                (chat_id, summary_text, _utcnow().isoformat()),
            )
        return summary_text

    def set_pref(self, key: str, value: Any) -> None:
        payload = json.dumps(value)
        with self._db() as conn:
            conn.execute(
                """
                INSERT INTO preferences (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key)
                DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
                """,
                (key, payload, _utcnow().isoformat()),
            )

    def get_pref(self, key: str, default: Any = None) -> Any:
        with self._db() as conn:
            row = conn.execute("SELECT value FROM preferences WHERE key = ?", (key,)).fetchone()
        if not row:
            return default
        try:
            return json.loads(row[0])
        except json.JSONDecodeError:
            return row[0]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _init_db(self) -> None:
        with self._db() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions(
                    chat_id TEXT PRIMARY KEY,
                    summary TEXT NOT NULL,
                    embedding BLOB,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS preferences(
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def _db(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.sessions_db)
        conn.row_factory = sqlite3.Row
        return conn

    def _load_facts(self, include_expired: bool = False) -> List[Dict[str, Any]]:
        if not self.facts_path.exists():
            return []
        facts: List[Dict[str, Any]] = []
        for line in self.facts_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if include_expired or not self._is_expired(entry):
                facts.append(entry)
        if not include_expired:
            self._persist_facts(facts)
        return facts

    def _persist_facts(self, facts: List[Dict[str, Any]]) -> None:
        with self.facts_path.open("w", encoding="utf-8") as handle:
            for entry in facts:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _is_expired(self, entry: Dict[str, Any]) -> bool:
        expires_at = entry.get("expires_at")
        if not expires_at:
            return False
        try:
            expires = datetime.fromisoformat(expires_at)
        except ValueError:
            return False
        return expires < _utcnow()

    def _tokenize(self, query: str) -> List[str]:
        return [token.lower() for token in query.split() if token.strip()]

    def _score_text(self, text: str, terms: List[str]) -> float:
        if not terms:
            return 0.5 if text else 0.0
        lower = text.lower()
        matches = sum(1 for term in terms if term in lower)
        return matches / len(terms)

    def _rank_facts(self, terms: List[str], k: int) -> List[Dict[str, Any]]:
        records = self._load_facts()
        scored = []
        for entry in records:
            score = self._score_text(entry.get("key", ""), terms) * 1.3
            score += self._score_text(entry.get("value", ""), terms)
            score += entry.get("confidence", 0.0)
            scored.append((score, entry))
        scored.sort(key=lambda item: item[0], reverse=True)
        top = []
        for score, entry in scored[:k]:
            enriched = dict(entry)
            enriched["score"] = round(score, 3)
            top.append(enriched)
        return top

    def _rank_sessions(self, terms: List[str], k: int) -> List[Dict[str, Any]]:
        with self._db() as conn:
            rows = conn.execute("SELECT chat_id, summary, updated_at FROM sessions").fetchall()
        scored = []
        for row in rows:
            score = self._score_text(row["summary"], terms)
            if not terms:
                # Bias to newest when no query specified.
                score += 0.1
            scored.append((score, dict(row)))
        scored.sort(key=lambda item: item[0], reverse=True)
        top = []
        for score, row in scored[:k]:
            row["score"] = round(score, 3)
            top.append(row)
        return top

    def _summarize_messages(self, messages: Sequence[Dict[str, Any]]) -> Optional[str]:
        if not messages:
            return None
        last_user = next(
            (msg.get("content", "") for msg in reversed(messages) if msg.get("role") == "user"),
            "",
        )
        last_astra = next(
            (msg.get("content", "") for msg in reversed(messages) if msg.get("role") != "user"),
            "",
        )
        parts = []
        if last_user:
            parts.append(f"User: {_clip(last_user)}.")
        if last_astra:
            parts.append(f"Astra: {_clip(last_astra)}.")
        summary = " ".join(parts).strip()
        return summary or None


MEMORY = Memory()

add_fact = MEMORY.add_fact
recall = MEMORY.recall
set_pref = MEMORY.set_pref
get_pref = MEMORY.get_pref
store_session_summary = MEMORY.store_session_summary

__all__ = ["Memory", "MEMORY", "add_fact", "recall", "set_pref", "get_pref", "store_session_summary"]
