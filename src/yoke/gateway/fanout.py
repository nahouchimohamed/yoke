"""Telemetry fan-out with per-subscriber backpressure."""
from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any


class Fanout:
    def __init__(self, maxsize: int = 4, drop_limit: int = 100, window_s: float = 10.0) -> None:
        self.maxsize = maxsize
        self.drop_limit = drop_limit
        self.window_s = window_s
        self._queues: dict[str, asyncio.Queue] = {}
        self._drops: dict[str, list[float]] = defaultdict(list)

    def subscribe(self, key: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=self.maxsize)
        self._queues[key] = q
        return q

    def unsubscribe(self, key: str) -> None:
        self._queues.pop(key, None)
        self._drops.pop(key, None)

    def publish(self, now_s: float, item: Any) -> list[str]:
        """Return subscriber keys that should be closed as slow consumers."""
        close: list[str] = []
        for key, q in list(self._queues.items()):
            if q.full():
                try:
                    q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
                self._drops[key].append(now_s)
                self._drops[key] = [t for t in self._drops[key] if now_s - t <= self.window_s]
                if len(self._drops[key]) >= self.drop_limit:
                    close.append(key)
            try:
                q.put_nowait(item)
            except asyncio.QueueFull:
                pass
        return close
