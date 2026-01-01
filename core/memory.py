"""Persistent memory system backed by ChromaDB."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Dict, List

from data import setup as data_setup

data_setup.ensure_directories()

try:  # pragma: no cover - optional dependency
    import chromadb
except ImportError:  # pragma: no cover - handled gracefully
    chromadb = None


ROOT_DIR = Path(__file__).resolve().parents[1]
MEMORY_PATH = ROOT_DIR / "data" / "memory"

_client = None
_collection = None


def _get_collection():
    global _client, _collection
    if chromadb is None:
        raise RuntimeError(
            "chromadb is not installed. Install it to use ASTRA's memory subsystem."
        )
    if _client is None:
        _client = chromadb.PersistentClient(path=str(MEMORY_PATH))
    if _collection is None:
        _collection = _client.get_or_create_collection(name="astra-memory")
    return _collection


def remember(text: str, metadata: Dict[str, Any] | None = None) -> str:
    """Store a text snippet with optional metadata."""
    collection = _get_collection()
    entry_id = str(uuid.uuid4())
    collection.add(
        ids=[entry_id],
        documents=[text],
        metadatas=[metadata or {}],
    )
    return entry_id


def recall(query: str) -> List[Dict[str, Any]]:
    """Return the top 3 similar memories for the query."""
    collection = _get_collection()
    results = collection.query(query_texts=[query], n_results=3)
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    ids = results.get("ids", [[]])[0]

    memories = []
    for entry_id, document, metadata in zip(ids, documents, metadatas):
        memories.append(
            {
                "id": entry_id,
                "text": document,
                "metadata": metadata,
            }
        )
    return memories


__all__ = ["remember", "recall"]

