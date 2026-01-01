"""Recommend stored skills for new user goals."""

from __future__ import annotations

from typing import List, Dict

from core.skills import get_library

try:  # pragma: no cover
    import chromadb
except ImportError:  # pragma: no cover
    chromadb = None

_collection = None


def _get_collection():
    global _collection
    if chromadb is None:
        raise RuntimeError("chromadb is required for skill recommendations.")
    if _collection is None:
        _collection = chromadb.Client().get_or_create_collection("astra-skill-recs")
    return _collection


def _sync_collection():
    collection = _get_collection()
    library = get_library()
    skills = library.list_skills()
    if not skills:
        return collection
    try:
        existing = collection.get()
        ids = existing.get("ids", [])
        if ids:
            collection.delete(ids=ids)
    except Exception:
        pass
    docs = [skill.description for skill in skills]
    metas = [{"name": skill.name} for skill in skills]
    ids = [skill.name for skill in skills]
    collection.add(ids=ids, documents=docs, metadatas=metas, embeddings=None)
    return collection


def recommend_skills(goal_text: str, top_k: int = 3) -> List[Dict[str, float]]:
    """Return the most relevant skills for the incoming goal."""
    library = get_library()
    if chromadb is None or not library.list_skills():
        return []
    collection = _sync_collection()
    try:
        results = collection.query(query_texts=[goal_text], n_results=top_k)
    except Exception:
        return []
    docs = results.get("documents", [[]])[0]
    distances = results.get("distances", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    recommendations = []
    for doc, distance, meta in zip(docs, distances, metas):
        score = 1 / (1 + distance) if distance is not None else 0
        recommendations.append(
            {
                "name": meta.get("name"),
                "description": doc,
                "score": round(score, 3),
            }
        )
    return recommendations


__all__ = ["recommend_skills"]
