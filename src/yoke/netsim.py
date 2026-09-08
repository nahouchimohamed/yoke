"""Delay, jitter, loss and reorder injection with seeded randomness."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

from yoke.clock import FakeClock

T = TypeVar("T")


@dataclass
class Scheduled(Generic[T]):
    deliver_at_ns: int
    item: T
    seq: int


@dataclass
class ImpairedLink(Generic[T]):
    clock: FakeClock
    delay_ms: float = 0.0
    jitter_ms: float = 0.0
    loss: float = 0.0
    reorder: float = 0.0
    seed: int = 0
    _rng: random.Random = field(init=False)
    _q: list[Scheduled[T]] = field(default_factory=list)
    _seq: int = 0

    def __post_init__(self) -> None:
        self._rng = random.Random(self.seed)

    def send(self, item: T) -> None:
        if self._rng.random() < self.loss:
            return
        delay = self.delay_ms + self._rng.uniform(-self.jitter_ms, self.jitter_ms)
        delay = max(0.0, delay)
        if self._rng.random() < self.reorder:
            delay += self._rng.uniform(0, self.jitter_ms * 2 + 1)
        self._seq += 1
        self._q.append(
            Scheduled(self.clock.now_ns() + int(delay * 1e6), item, self._seq)
        )
        self._q.sort(key=lambda s: (s.deliver_at_ns, s.seq))

    def recv_ready(self) -> list[T]:
        now = self.clock.now_ns()
        ready = [s for s in self._q if s.deliver_at_ns <= now]
        self._q = [s for s in self._q if s.deliver_at_ns > now]
        return [s.item for s in ready]
