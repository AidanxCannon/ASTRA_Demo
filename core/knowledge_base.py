"""Simple knowledge base for reference documents."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from core import brain
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
KB_DIR = ROOT_DIR / "data" / "knowledge_base"
KB_PATH = KB_DIR / "documents.json"
KB_DIR.mkdir(parents=True, exist_ok=True)


def add_document(path: str, tags: List[str]) -> None:
    KB_DIR.mkdir(parents=True, exist_ok=True)
    data = _load()
    content = Path(path).read_text(encoding="utf-8")
    data.append({"path": path, "tags": tags, "content": content})
    _save(data)


def query_documents(query: str) -> List[Dict[str, str]]:
    results = []
    for doc in _load():
        if query.lower() in doc["content"].lower() or any(query.lower() in tag.lower() for tag in doc["tags"]):
            results.append(doc)
    return results


def summarize_documents(docs: List[Dict[str, str]]) -> str:
    if not docs:
        return "No relevant documents found."
    preview = "\n".join(f"Doc: {doc['path']}\n{doc['content'][:500]}" for doc in docs[:5])
    prompt = f"Summarize the following documents:\n{preview}"
    return brain.think(prompt, task_type="analysis", model="llama3:8b")


def _load() -> List[Dict[str, str]]:
    if KB_PATH.exists():
        try:
            return json.loads(KB_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
    return []


def _save(data: List[Dict[str, str]]) -> None:
    KB_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


__all__ = ["add_document", "query_documents", "summarize_documents"]

