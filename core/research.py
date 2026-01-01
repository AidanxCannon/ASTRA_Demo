"""High-level research orchestration with synthesis and citations."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from core.persistent_memory import MEMORY as PERSISTENT_MEMORY
from core.tools.web import WebTool


def _domain(url: str) -> str:
    try:
        return urlparse(url).netloc or url
    except Exception:
        return url


@dataclass
class SourceRecord:
    id: str
    title: str
    url: str
    snippet: str
    provider: str
    domain: str
    author: Optional[str] = None
    published: Optional[str] = None
    clean_text: str = ""
    links: List[str] = None
    score: float = 0.0


class ResearchManager:
    def __init__(self, web_tool: Optional[WebTool] = None, data_dir: str | Path = "data/research") -> None:
        self.web = web_tool or WebTool()
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    def run(self, goal: str, top_sources: int = 5) -> Dict[str, Any]:
        memory = PERSISTENT_MEMORY.recall(goal, k=5)
        queries = self._build_queries(goal, memory)
        raw_results = self._collect_results(queries, top_sources * 3)
        curated = self._enrich_sources(raw_results, top_sources)
        notes, quotes = self._extract_notes_and_quotes(curated)
        answer = self._synthesize(goal, notes, curated)
        graph = self._build_graph(curated)
        return {
            "goal": goal,
            "queries": queries,
            "sources": [self._source_to_dict(src) for src in curated],
            "notes": notes,
            "quotes": quotes,
            "answer": answer,
            "graph": graph,
        }

    def render_markdown(self, result: Dict[str, Any]) -> str:
        lines = [f"# Research Brief\n", f"**Goal:** {result['goal']}\n", "## Answer", result.get("answer", ""), ""]
        lines.append("## Sources")
        for idx, source in enumerate(result.get("sources", []), 1):
            author = f" — {source['author']}" if source.get("author") else ""
            date = f" ({source['published'][:10]})" if source.get("published") else ""
            lines.append(f"{idx}. [{source['title']}]({source['url']}) — {source['domain']}{author}{date}")
        lines.append("")
        lines.append("## Key Notes")
        for note in result.get("notes", []):
            cite = self._cite_index(result.get("sources", []), note["source_id"])
            lines.append(f"- {note['text']} [{cite}]")
        lines.append("")
        lines.append("## Quotes")
        for quote in result.get("quotes", []):
            cite = self._cite_index(result.get("sources", []), quote["source_id"])
            lines.append(f"> {quote['text']}  \n> — Source [{cite}]")
        return "\n".join(lines).strip() + "\n"

    def export_markdown(self, result: Dict[str, Any], task_id: str) -> Path:
        md = self.render_markdown(result)
        path = self.data_dir / f"{task_id}.md"
        path.write_text(md, encoding="utf-8")
        json_path = self.data_dir / f"{task_id}.json"
        json_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    # ------------------------------------------------------------------
    def _build_queries(self, goal: str, memory: Dict[str, Any]) -> List[str]:
        queries = {goal.strip()}
        for fact in memory.get("facts", []):
            queries.add(f"{fact.get('key')} {fact.get('value')}")
        for session in memory.get("sessions", []):
            summary = session.get("summary", "")
            if summary:
                queries.add(f"{goal} {summary[:80]}")
        return list(queries)[:5]

    def _collect_results(self, queries: List[str], limit: int) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for query in queries:
            response = self.web.run({"action": "search", "query": query, "limit": limit})
            if not response.ok or not response.data:
                continue
            for item in response.data.get("results", []):
                enriched = dict(item)
                enriched["query"] = query
                results.append(enriched)
        return results

    def _enrich_sources(self, raw_results: List[Dict[str, Any]], top_sources: int) -> List[SourceRecord]:
        ranked: List[SourceRecord] = []
        seen_domains = set()
        for idx, item in enumerate(raw_results):
            url = item.get("url")
            if not url:
                continue
            domain = _domain(url)
            if domain in seen_domains and len(ranked) >= top_sources:
                continue
            scrape = self.web.run({"action": "scrape", "url": url})
            if not scrape.ok or not scrape.data:
                continue
            seen_domains.add(domain)
            data = scrape.data
            record = SourceRecord(
                id=f"S{len(ranked)+1}",
                title=item.get("title") or data.get("title") or url,
                url=url,
                snippet=item.get("snippet", ""),
                provider=item.get("provider", ""),
                domain=domain,
                author=data.get("author"),
                published=data.get("published"),
                clean_text=data.get("clean_text", ""),
                links=data.get("links", []),
            )
            record.score = self._score_source(record, item.get("query", ""))
            ranked.append(record)
            if len(ranked) >= top_sources:
                break
        ranked.sort(key=lambda src: src.score, reverse=True)
        return ranked

    def _score_source(self, source: SourceRecord, query: str) -> float:
        score = 1.0
        if source.provider == "wikipedia":
            score += 0.2
        overlap = sum(1 for token in query.lower().split() if token in source.clean_text.lower())
        score += overlap * 0.05
        if source.published:
            score += 0.1
        return score

    def _extract_notes_and_quotes(self, sources: List[SourceRecord]) -> tuple[list[Dict[str, Any]], list[Dict[str, Any]]]:
        notes: List[Dict[str, Any]] = []
        quotes: List[Dict[str, Any]] = []
        for source in sources:
            sentences = re.split(r"(?<=[.!?])\s+", source.clean_text)
            for sentence in sentences:
                normalized = sentence.strip()
                if not normalized:
                    continue
                word_count = len(normalized.split())
                if 6 <= word_count <= 25:
                    quotes.append({"source_id": source.id, "text": normalized})
                if 12 <= word_count <= 40 and len(notes) < 10:
                    notes.append({"source_id": source.id, "text": normalized})
            if len(quotes) >= 10 and len(notes) >= 10:
                break
        if not notes:
            for source in sources:
                summary = source.snippet or source.clean_text[:160]
                if summary:
                    notes.append({"source_id": source.id, "text": summary})
        return notes[:10], quotes[:10]

    def _synthesize(self, goal: str, notes: List[Dict[str, Any]], sources: List[Dict[str, Any]]) -> str:
        if not notes:
            return f"No strong evidence collected for: {goal}"
        lines = [f"{goal.strip()}"]
        for note in notes[:5]:
            cite = self._cite_index(sources, note["source_id"])
            lines.append(f"- {note['text']} [{cite}]")
        return "\n".join(lines)

    def _build_graph(self, sources: List[SourceRecord]) -> Dict[str, Any]:
        nodes = [{"id": source.id, "title": source.title, "domain": source.domain} for source in sources]
        edges = []
        domains = {source.domain: source.id for source in sources}
        for source in sources:
            for link in source.links or []:
                target_domain = _domain(link)
                if target_domain in domains and target_domain != source.domain:
                    edges.append({"from": source.id, "to": domains[target_domain]})
        return {"nodes": nodes, "edges": edges}

    def _cite_index(self, sources: List[Dict[str, Any]], source_id: str) -> int:
        for idx, source in enumerate(sources, 1):
            if source.get("id") == source_id:
                return idx
        return 0

    def _source_to_dict(self, source: SourceRecord) -> Dict[str, Any]:
        return {
            "id": source.id,
            "title": source.title,
            "url": source.url,
            "snippet": source.snippet,
            "provider": source.provider,
            "domain": source.domain,
            "author": source.author,
            "published": source.published,
            "clean_text": source.clean_text,
            "score": round(source.score, 3),
        }


RESEARCH_MANAGER = ResearchManager()


def run_research_worker(task_id: str, prompt: str, *, top_sources: int = 5, task_type: str = "research"):
    result = RESEARCH_MANAGER.run(prompt, top_sources)
    md_path = RESEARCH_MANAGER.export_markdown(result, task_id)
    return {"result": result, "markdown": str(md_path), "task_id": task_id}


__all__ = ["ResearchManager", "RESEARCH_MANAGER", "run_research_worker"]
