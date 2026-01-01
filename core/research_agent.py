"""Async research pipeline with streaming progress callbacks."""

from __future__ import annotations

import asyncio
import sys
import traceback
from typing import Any, Callable, Dict, List, Optional

from core import state_bus
from core.tools import web

ProgressCallback = Callable[[str, Any], None]


def _log(message: str) -> None:
    print(f"[RESEARCH] {message}", file=sys.stderr, flush=True)


async def run_research(query: str, progress_callback: Optional[ProgressCallback] = None) -> Dict[str, Any]:
    """Run end-to-end research and stream updates via callback."""

    def emit(stage: str, payload: Any) -> None:
        if progress_callback:
            try:
                progress_callback(stage, payload)
            except Exception:
                traceback.print_exc()

    _log(f"Starting research for '{query}'")
    emit("status", f"🔍 Searching for '{query}'…")
    results: Dict[str, Any] = {"sources": [], "quotes": [], "notes": []}
    try:
        search_results = await web.search(query, max_results=6)
        if not search_results:
            emit("status", "No sources found. Try another query.")
            emit("done", results)
            return results
        _log(f"Search results count: {len(search_results)}")
        results["sources"] = search_results
        emit("sources", search_results)

        capped = search_results[:5]
        for index, source in enumerate(capped, start=1):
            emit("status", f"Scraping source {index}/{len(capped)}…")
            try:
                text = await web.scrape(source["url"])
                _log(f"Scraped {len(text)} chars from {source['url']}")
                if not text:
                    continue
                quotes = extract_quotes(text)
                notes = summarize_to_notes(text)
                if quotes:
                    results["quotes"].extend(quotes)
                    emit("quotes", quotes)
                if notes:
                    results["notes"].extend(notes)
                    emit("notes", notes)
            except Exception as exc:
                traceback.print_exc()
                emit("error", f"Failed to scrape {source['url']}: {exc}")
        if not results["quotes"] and not results["notes"]:
            emit("status", "Finished scraping, but no concise quotes were found.")

        emit("summary_status", "🧠 Generating AI summary…")
        synthesis = await summarize_findings(
            query,
            results["notes"],
            results["quotes"],
            on_chunk=lambda chunk: emit("summary_stream", chunk),
        )
        emit("summary_status", "")
        results.update(synthesis)
        emit("summary", synthesis)
        emit("status", "Completed ✓")
        emit("done", results)
        _log("Completed successfully")
        return results
    except Exception as exc:  # pragma: no cover - defensive logging
        traceback.print_exc()
        emit("error", str(exc))
        emit("done", results)
        return results


def extract_quotes(text: str) -> List[str]:
    """Return up to three short quotes (<25 words)."""
    quotes: List[str] = []
    for sentence in text.replace("\n", " ").split("."):
        normalized = sentence.strip()
        if not normalized:
            continue
        words = normalized.split()
        if 5 < len(words) < 25:
            quotes.append(" ".join(words))
        if len(quotes) >= 3:
            break
    return quotes


def summarize_to_notes(text: str) -> List[str]:
    """Basic placeholder summarizer that provides short notes."""
    snippet = " ".join(text.split())
    if not snippet:
        return []
    chunk = snippet[:200]
    if len(snippet) > 200:
        chunk += "…"
    return [chunk]


async def summarize_findings(
    query: str,
    notes: List[str],
    quotes: List[str],
    on_chunk: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """Use the local brain interface to produce a summary + recommendations."""
    if not notes and not quotes:
        if on_chunk:
            on_chunk("No findings available to summarize.\n")
        return {"summary": "No findings available to summarize.", "recommendations": []}
    from core import brain

    findings = "\n".join(f"- {note}" for note in (notes + quotes))
    prompt = (
        "You are an AI research assistant. Summarize the findings below in one concise paragraph, "
        "then list 3-5 actionable next-step recommendations.\n"
        f"Topic: {query}\nFindings:\n{findings}\n\nRespond strictly in the format:\n"
        "Summary: <one paragraph>\nRecommendations:\n1. <step>\n2. <step>\n..."
    )
    buffer: List[str] = []
    stream_started = False
    try:
        async for event in brain.stream_chat_response(prompt, task="research_summary"):
            status = event.get("status")
            token = event.get("partial", "")
            if status == "streaming" and token:
                buffer.append(token)
                state_bus.stream_chunk("research_summary", token)
                if on_chunk:
                    on_chunk(token)
                stripped = token.strip()
                if stripped:
                    stream_started = True
                    print(f"[STREAM] {stripped}", end="", file=sys.stderr, flush=True)
            if status in {"complete", "flushed"}:
                break
            if status in {"error", "connection_error"}:
                _log(f"Summary generation issue: {status}")
                break
    except Exception as exc:
        _log(f"Summary generation failed: {exc}")
        text = notes[0] if notes else "Research completed."
        return {"summary": text, "recommendations": []}
    finally:
        if stream_started:
            print("\n[STREAM END]\n", file=sys.stderr, flush=True)
        state_bus.stream_complete("research_summary")
    text = "".join(buffer).strip()
    if not text:
        text = notes[0] if notes else "Research completed."
    summary, recommendations = _parse_summary_response(text)
    return {"summary": summary, "recommendations": recommendations}


def _parse_summary_response(response: str) -> tuple[str, List[str]]:
    summary_text = ""
    recommendations: List[str] = []
    lines = response.splitlines()
    capture_recs = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith("summary:"):
            summary_text = stripped.split(":", 1)[1].strip()
            capture_recs = False
        elif stripped.lower().startswith("recommendations"):
            capture_recs = True
        elif capture_recs and (stripped[0].isdigit() or stripped.startswith("-")):
            cleaned = stripped.split(".", 1)[-1].strip()
            recommendations.append(cleaned)
    if not summary_text:
        summary_text = response.strip()
    return summary_text, recommendations[:5]


__all__ = ["run_research", "extract_quotes", "summarize_to_notes", "summarize_findings"]
