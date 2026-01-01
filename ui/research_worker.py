from __future__ import annotations

import asyncio
from PyQt6.QtCore import QThread, pyqtSignal


class ResearchWorker(QThread):
    progress = pyqtSignal(str, object)

    def __init__(self, query: str) -> None:
        super().__init__()
        self.query = query

    def run(self) -> None:
        from core.research_agent import run_research

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        def callback(stage: str, payload):
            self.progress.emit(stage, payload)

        try:
            loop.run_until_complete(run_research(self.query, callback))
        except Exception as exc:  # pragma: no cover - defensive
            self.progress.emit("error", str(exc))
        finally:
            loop.close()


class SummaryWorker(QThread):
    summary_ready = pyqtSignal(dict)
    stream_chunk = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, query: str, notes: List[str], quotes: List[str]) -> None:
        super().__init__()
        self.query = query
        self.notes = notes
        self.quotes = quotes

    def run(self) -> None:
        from core.research_agent import summarize_findings

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        def on_chunk(chunk: str) -> None:
            self.stream_chunk.emit(chunk)

        try:
            result = loop.run_until_complete(summarize_findings(self.query, self.notes, self.quotes, on_chunk=on_chunk))
            self.summary_ready.emit(result)
        except Exception as exc:  # pragma: no cover - defensive
            self.error.emit(str(exc))
        finally:
            loop.close()
