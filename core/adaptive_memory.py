"""Adaptive long-term memory using ChromaDB embeddings."""

from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from core import brain
from data import setup as data_setup

data_setup.ensure_directories()


def _env_flag(name: str, default: bool = True) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() not in {"0", "false", "no", "off"}


ADAPTIVE_MEMORY_ENABLED = _env_flag("ASTRA_ADAPTIVE_MEMORY", True)

if ADAPTIVE_MEMORY_ENABLED:
    try:  # pragma: no cover
        from core.memory_layer import get_chroma_client
    except Exception:  # pragma: no cover
        get_chroma_client = None  # type: ignore[assignment]
else:  # pragma: no cover - disabled path
    get_chroma_client = None

HAS_CHROMA = get_chroma_client is not None
ROOT_DIR = Path(__file__).resolve().parents[1]
STORE_PATH = ROOT_DIR / "data" / "memory" / "adaptive"
STORE_PATH.mkdir(parents=True, exist_ok=True)
FALLBACK_PATH = STORE_PATH / "fallback.jsonl"

_client = None
_collection = None
_last_interaction: Dict[str, str] | None = None


def _get_collection():
    global _client, _collection
    if get_chroma_client is None:
        raise RuntimeError("chromadb must be installed for adaptive memory.")
    if _client is None:
        _client = get_chroma_client()
    if _collection is None:
        _collection = _client.get_or_create_collection("astra-adaptive-memory")
    return _collection


def store_interaction(user_msg: str, astra_reply: str, context_tags: Optional[List[str]] = None) -> str:
    """Summarize, embed, and store a conversational exchange."""
    if not ADAPTIVE_MEMORY_ENABLED:
        return ""
    global _last_interaction
    _last_interaction = {"user": user_msg, "astra": astra_reply}
    summary = summarize_interaction()
    metadata = {
        "user": user_msg,
        "reply": astra_reply,
        "tags": context_tags or [],
        "timestamp": datetime.utcnow().isoformat(),
    }
    return embed_and_add(summary, metadata)


def summarize_interaction(interactions: Optional[List[Dict[str, str]]] = None) -> str:
    """Summarize either a provided batch or the most recent exchange."""
    if not ADAPTIVE_MEMORY_ENABLED:
        return ""
    if interactions:
        body = "\n".join(
            f"User: {item.get('user')} | ASTRA: {item.get('astra')}" for item in interactions
        )
        prompt = (
            "Summarize the following interactions in two concise sentences focusing on preferences "
            f"and progress:\n{body}\nSummary:"
        )
    else:
        if not _last_interaction:
            return ""
        prompt = (
            "Summarize the following user-assistant exchange in two concise sentences."
            f"\nUser: {_last_interaction['user']}\nASTRA: {_last_interaction['astra']}\nSummary:"
        )
    try:
        return brain.think(prompt, task_type="analysis", model="phi3:3.8b")
    except Exception:
        body = prompt.split("Summary:")[-1].strip()
        fallback = body or "Simulated summary."
        timestamp = datetime.utcnow().isoformat()
        return f"{fallback} (generated {timestamp})"


def embed_and_add(summary: str, metadata: Dict[str, str]) -> str:
    if not ADAPTIVE_MEMORY_ENABLED:
        return ""
    doc_id = str(uuid.uuid4())
    if chromadb is None:
        _write_fallback({"id": doc_id, "summary": summary, "metadata": metadata})
        return doc_id
    collection = _get_collection()
    collection.add(ids=[doc_id], documents=[summary], metadatas=[metadata])
    return doc_id


def query_memory(query: str, top_k: int = 5) -> List[Dict[str, str]]:
    if not ADAPTIVE_MEMORY_ENABLED:
        return []
    if get_chroma_client is None:
        return _read_fallback(limit=top_k)
    collection = _get_collection()
    results = collection.query(query_texts=[query], n_results=top_k)
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    ids = results.get("ids", [[]])[0]
    return [
        {"id": doc_id, "summary": doc, "metadata": meta}
        for doc_id, doc, meta in zip(ids, docs, metas)
    ]


def decay_memory(max_age_days: int = 30, max_records: int = 500) -> None:
    """Remove stale or excess memories to keep the set current."""
    if not ADAPTIVE_MEMORY_ENABLED:
        return
    if get_chroma_client is None:
        if FALLBACK_PATH.exists():
            try:
                FALLBACK_PATH.unlink()
            except OSError:
                pass
        return
    collection = _get_collection()
    all_ids = collection.get()["ids"]
    metadatas = collection.get()["metadatas"]
    docs = collection.get()["documents"]
    pruned_ids = []
    cutoff = datetime.utcnow() - timedelta(days=max_age_days)
    for doc_id, meta, doc in zip(all_ids, metadatas, docs):
        timestamp = meta.get("timestamp")
        if timestamp and datetime.fromisoformat(timestamp) < cutoff:
            pruned_ids.append(doc_id)
    if len(all_ids) - len(pruned_ids) > max_records:
        overflow = len(all_ids) - len(pruned_ids) - max_records
        pruned_ids.extend(all_ids[:overflow])
    if pruned_ids:
        collection.delete(ids=pruned_ids)


def recent_interactions(limit: int = 50) -> List[Dict[str, str]]:
    """Return recent stored memories with original metadata if available."""
    if not ADAPTIVE_MEMORY_ENABLED:
        return []
    if get_chroma_client is None:
        return _read_fallback(limit=limit)
    collection = _get_collection()
    data = collection.get()
    docs = data.get("documents", [])
    metas = data.get("metadatas", [])
    combined = list(zip(docs, metas))
    combined.sort(key=lambda pair: pair[1].get("timestamp", ""), reverse=True)
    interactions = []
    for doc, meta in combined[:limit]:
        interactions.append(
            {
                "summary": doc,
                "user": meta.get("user", ""),
                "astra": meta.get("reply", ""),
                "metadata": meta,
            }
        )
    return interactions


def _write_fallback(entry: Dict[str, Any]) -> None:
    FALLBACK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with FALLBACK_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _read_fallback(limit: int) -> List[Dict[str, Any]]:
    if not FALLBACK_PATH.exists():
        return []
    entries: List[Dict[str, Any]] = []
    with FALLBACK_PATH.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    entries = entries[-limit:]
    return [
        {
            "id": entry.get("id", ""),
            "summary": entry.get("summary", ""),
            "metadata": entry.get("metadata", {}),
        }
        for entry in entries
    ]


__all__ = [
    "store_interaction",
    "summarize_interaction",
    "embed_and_add",
    "query_memory",
    "decay_memory",
    "recent_interactions",
]
