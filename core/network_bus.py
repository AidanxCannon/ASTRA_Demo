"""Local-only async message bus for ASTRA agents."""

from __future__ import annotations

import asyncio
import json
from collections import defaultdict, deque
from datetime import datetime
from typing import Any, Deque, Dict

CHANNELS = ("status", "errors", "requests", "results")


class NetworkBus:
    def __init__(self) -> None:
        self.queues: Dict[str, asyncio.Queue] = {channel: asyncio.Queue() for channel in CHANNELS}
        self.history: Dict[str, Deque[Dict[str, Any]]] = {
            channel: deque(maxlen=200) for channel in CHANNELS
        }

    async def publish(self, channel: str, sender: str, payload: Dict[str, Any]) -> None:
        if channel not in self.queues:
            raise ValueError(f"Unknown channel {channel}")
        message = {
            "timestamp": datetime.utcnow().isoformat(),
            "channel": channel,
            "sender": sender,
            "payload": payload,
        }
        await self.queues[channel].put(message)
        self.history[channel].append(message)

    async def subscribe(self, channel: str) -> asyncio.Queue:
        if channel not in self.queues:
            raise ValueError(f"Unknown channel {channel}")
        return self.queues[channel]

    def get_recent_messages(self, channel: str, limit: int = 50) -> list[Dict[str, Any]]:
        if channel not in self.history:
            return []
        return list(self.history[channel])[-limit:]


NETWORK_BUS = NetworkBus()


def publish_sync(channel: str, sender: str, payload: Dict[str, Any]) -> None:
    asyncio.run(NETWORK_BUS.publish(channel, sender, payload))


def get_channel_history(channel: str, limit: int = 50) -> list[Dict[str, Any]]:
    return NETWORK_BUS.get_recent_messages(channel, limit)


__all__ = ["NETWORK_BUS", "publish_sync", "get_channel_history"]

