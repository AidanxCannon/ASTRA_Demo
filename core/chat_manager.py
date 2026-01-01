"""Persistent chat management for ASTRA."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional


class ChatManager:
    """Handles chat instance creation, loading, saving, and metadata management."""

    def __init__(
        self,
        root_dir: str | Path = "data/chats",
        metadata_path: str | Path = "data/metadata.json",
    ) -> None:
        self.root = Path(root_dir)
        self.root.mkdir(parents=True, exist_ok=True)
        self.metadata_path = Path(metadata_path)
        self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._metadata: Dict[str, any] = {"chats": [], "last_opened": None}
        self._load_metadata()

    # ------------------------------------------------------------------
    # Metadata helpers
    # ------------------------------------------------------------------
    def _load_metadata(self) -> None:
        if self.metadata_path.exists():
            try:
                self._metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                # Corrupted metadata; reset
                self._metadata = {"chats": [], "last_opened": None}
        else:
            self._persist_metadata()

    def _persist_metadata(self) -> None:
        with self._lock:
            self.metadata_path.write_text(
                json.dumps(self._metadata, indent=2),
                encoding="utf-8",
            )

    def _chat_file(self, chat_id: str) -> Path:
        return self.root / f"{chat_id}.json"

    def _get_meta(self, chat_id: str) -> Optional[dict]:
        for entry in self._metadata["chats"]:
            if entry["id"] == chat_id:
                return entry
        return None

    # ------------------------------------------------------------------
    # CRUD operations
    # ------------------------------------------------------------------
    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def new_chat(self, title: str = "Untitled Chat") -> dict:
        timestamp = self._now().strftime("%Y%m%d_%H%M%S")
        chat_id = f"instance_{timestamp}"
        record = {
            "id": chat_id,
            "created_at": self._now().isoformat(),
            "updated_at": self._now().isoformat(),
            "title": title,
            "messages": [],
        }
        self.save_chat(chat_id, record)
        meta_entry = {
            "id": chat_id,
            "title": title,
            "created_at": record["created_at"],
            "updated_at": record["updated_at"],
            "pinned": False,
            "favorite": False,
        }
        self._metadata["chats"].append(meta_entry)
        self._metadata["last_opened"] = chat_id
        self._persist_metadata()
        return record

    def load_chat(self, chat_id: str) -> dict:
        chat_path = self._chat_file(chat_id)
        if not chat_path.exists():
            raise FileNotFoundError(f"Chat {chat_id} not found.")
        return json.loads(chat_path.read_text(encoding="utf-8"))

    def save_chat(self, chat_id: str, data: dict) -> None:
        chat_path = self._chat_file(chat_id)
        data["updated_at"] = self._now().isoformat()
        chat_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        meta = self._get_meta(chat_id)
        if meta:
            meta["updated_at"] = data["updated_at"]
            meta["title"] = data.get("title", meta["title"])
            self._persist_metadata()

    def append_message(
        self, chat_id: str, role: str, content: str, timestamp: Optional[str] = None
    ) -> Optional[dict]:
        normalized = (content or "").strip()
        if not normalized:
            return None
        try:
            chat = self.load_chat(chat_id)
        except FileNotFoundError:
            return None

        messages = chat.setdefault("messages", [])
        if messages:
            last = messages[-1]
            if last.get("role") == role and last.get("content") == normalized:
                # Already persisted (e.g., UI + controller both confirming the same chunk).
                return chat

        messages.append(
            {
                "role": role,
                "content": normalized,
                "timestamp": timestamp or self._now().isoformat(),
            }
        )
        self.save_chat(chat_id, chat)
        return chat

    def get_messages(self, chat_id: str) -> List[dict]:
        chat = self.load_chat(chat_id)
        return list(chat.get("messages", []))

    def rename_chat(self, chat_id: str, new_title: str) -> None:
        chat = self.load_chat(chat_id)
        chat["title"] = new_title
        self.save_chat(chat_id, chat)

    def delete_chat(self, chat_id: str) -> None:
        chat_path = self._chat_file(chat_id)
        if chat_path.exists():
            chat_path.unlink()
        self._metadata["chats"] = [c for c in self._metadata["chats"] if c["id"] != chat_id]
        if self._metadata.get("last_opened") == chat_id:
            self._metadata["last_opened"] = None
        self._persist_metadata()

    def duplicate_chat(self, chat_id: str) -> dict:
        original = self.load_chat(chat_id)
        duplicate = original.copy()
        duplicate["messages"] = list(original.get("messages", []))
        duplicate["title"] = f"{original.get('title', 'Untitled')} (Copy)"
        new_chat = self.new_chat(title=duplicate["title"])
        duplicate["id"] = new_chat["id"]
        duplicate["created_at"] = new_chat["created_at"]
        duplicate["messages"] = list(original.get("messages", []))
        self.save_chat(duplicate["id"], duplicate)
        return duplicate

    # ------------------------------------------------------------------
    # Metadata queries
    # ------------------------------------------------------------------
    def list_chats(self, limit: Optional[int] = None) -> List[dict]:
        chats = sorted(
            self._metadata["chats"],
            key=lambda x: (not x.get("pinned", False), x.get("updated_at", "")),
            reverse=True,
        )
        return chats[:limit] if limit else chats

    def search_chats(self, query: str) -> List[dict]:
        query = query.lower()
        results = []
        for meta in self._metadata["chats"]:
            if query in meta["title"].lower():
                results.append(meta)
                continue
            chat_file = self._chat_file(meta["id"])
            if chat_file.exists():
                data = json.loads(chat_file.read_text(encoding="utf-8"))
                if any(query in msg.get("content", "").lower() for msg in data.get("messages", [])):
                    results.append(meta)
        return results

    def set_last_opened(self, chat_id: str) -> None:
        self._metadata["last_opened"] = chat_id
        self._persist_metadata()

    def get_last_opened(self) -> Optional[str]:
        return self._metadata.get("last_opened")

    def set_pinned(self, chat_id: str, pinned: bool) -> None:
        meta = self._get_meta(chat_id)
        if not meta:
            return
        meta["pinned"] = pinned
        self._persist_metadata()

    def set_favorite(self, chat_id: str, favorite: bool) -> None:
        meta = self._get_meta(chat_id)
        if not meta:
            return
        meta["favorite"] = favorite
        self._persist_metadata()


__all__ = ["ChatManager"]
