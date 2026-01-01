"""Lightweight in-process pub/sub bus for ASTRA UI updates."""

from __future__ import annotations

import json
import time
from collections import deque
from datetime import datetime
from pathlib import Path
import logging
from threading import Lock
from typing import Any, Callable, Deque, Dict, List

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
STATE_BUS_LOG_DIR = ROOT_DIR / "data" / "logs" / "state_bus"
STATE_BUS_LOG_DIR.mkdir(parents=True, exist_ok=True)

TOPICS = (
    "trace",
    "audit",
    "status",
    "thoughts",
    "errors",
    "reflection",
    "approvals",
    "stream_update",
    "progress_update",
    "selfheal_suggestion",
    "heartbeat",
    "task_complete",
    "stream_complete",
)
PERSIST_TOPICS = {
    "trace",
    "audit",
    "status",
    "reflection",
    "approvals",
    "selfheal_suggestion",
    "task_complete",
}
NON_THROTTLED_TOPICS = {"stream_update", "heartbeat"}

TopicCallback = Callable[[Dict[str, Any]], None]


class StateBus:
    """Small synchronous pub/sub utility with ring buffer history."""

    def __init__(self, buffer_size: int = 500) -> None:
        self._buffer_size = buffer_size
        self._buffers: Dict[str, Deque[Dict[str, Any]]] = {
            topic: deque(maxlen=buffer_size) for topic in TOPICS
        }
        self._subscribers: Dict[str, List[TopicCallback]] = {topic: [] for topic in TOPICS}
        self._lock = Lock()
        self._throttle_state = {
            topic: {"window": time.time(), "count": 0, "pending": 0, "last_emit": 0.0} for topic in TOPICS
        }
        self._reduced_updates = False
        self._max_rate = 20
        self._min_interval = 0.15
        self._stream_chunk_callbacks: List[Callable[[str, str], None]] = []
        self._stream_complete_callbacks: List[Callable[[str], None]] = []

    def publish(self, topic: str, data: Dict[str, Any]) -> Dict[str, Any]:
        if topic not in self._buffers:
            raise ValueError(f"Unknown topic '{topic}'")
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "topic": topic,
            "data": data,
        }
        if self._should_throttle(topic):
            return entry
        self._append_entry(topic, entry)
        return entry

    def subscribe(self, topic: str, callback: TopicCallback) -> None:
        if topic not in self._subscribers:
            raise ValueError(f"Unknown topic '{topic}'")
        with self._lock:
            self._subscribers[topic].append(callback)

    def get_buffer(self, topic: str, tail: int = 200) -> List[Dict[str, Any]]:
        if topic not in self._buffers:
            raise ValueError(f"Unknown topic '{topic}'")
        with self._lock:
            buffered = list(self._buffers[topic])[-tail:]
        return buffered

    def _persist(self, topic: str, entry: Dict[str, Any]) -> None:
        log_file = STATE_BUS_LOG_DIR / f"{topic}.jsonl"
        with log_file.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _append_entry(self, topic: str, entry: Dict[str, Any]) -> None:
        with self._lock:
            self._buffers[topic].append(entry)
            callbacks = list(self._subscribers[topic])
            self._throttle_state[topic]["last_emit"] = time.time()
        if topic in PERSIST_TOPICS:
            self._persist(topic, entry)
        for callback in callbacks:
            try:
                callback(entry)
            except Exception:
                continue

    def _should_throttle(self, topic: str) -> bool:
        state = self._throttle_state[topic]
        now = time.time()
        if topic in NON_THROTTLED_TOPICS:
            state["last_emit"] = now
            return False
        limit = 10 if self._reduced_updates else self._max_rate
        if now - state["last_emit"] < self._min_interval:
            state["pending"] += 1
            return True
        if now - state["window"] >= 1:
            if state["pending"] > 0:
                summary = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "topic": topic,
                    "data": {"event": "throttled", "dropped": state["pending"]},
                }
                self._append_entry(topic, summary)
                state["pending"] = 0
            state["window"] = now
            state["count"] = 0
        if state["count"] >= limit:
            state["pending"] += 1
            return True
        state["count"] += 1
        return False

    def set_reduced_updates(self, enabled: bool) -> None:
        self._reduced_updates = enabled

    def subscribe_stream(
        self,
        on_chunk: Callable[[str, str], None] | None = None,
        on_complete: Callable[[str], None] | None = None,
    ) -> None:
        with self._lock:
            if on_chunk:
                self._stream_chunk_callbacks.append(on_chunk)
            if on_complete:
                self._stream_complete_callbacks.append(on_complete)

    def stream_chunk(self, task_id: str, text: str) -> None:
        with self._lock:
            callbacks = list(self._stream_chunk_callbacks)
        for callback in callbacks:
            try:
                callback(text, task_id)
            except Exception:
                logging.exception("Stream chunk callback failed")

    def stream_complete(self, task_id: str) -> None:
        with self._lock:
            callbacks = list(self._stream_complete_callbacks)
        for callback in callbacks:
            try:
                callback(task_id)
            except Exception:
                logging.exception("Stream complete callback failed")


STATE_BUS = StateBus()


def publish(topic: str, data: Dict[str, Any]) -> Dict[str, Any]:
    return STATE_BUS.publish(topic, data)


def subscribe(topic: str, callback: TopicCallback) -> None:
    STATE_BUS.subscribe(topic, callback)


def get_buffer(topic: str, tail: int = 200) -> List[Dict[str, Any]]:
    return STATE_BUS.get_buffer(topic, tail)


def set_reduced_updates(enabled: bool) -> None:
    STATE_BUS.set_reduced_updates(enabled)


def subscribe_stream(
    on_chunk: Callable[[str, str], None] | None = None,
    on_complete: Callable[[str], None] | None = None,
) -> None:
    STATE_BUS.subscribe_stream(on_chunk, on_complete)


def stream_chunk(task_id: str, text: str) -> None:
    STATE_BUS.stream_chunk(task_id, text)


def stream_complete(task_id: str) -> None:
    STATE_BUS.stream_complete(task_id)


__all__ = [
    "STATE_BUS",
    "publish",
    "subscribe",
    "get_buffer",
    "set_reduced_updates",
    "subscribe_stream",
    "stream_chunk",
    "stream_complete",
    "TOPICS",
]
