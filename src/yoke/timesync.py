"""Clock offset estimation from four-timestamp exchanges."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class SyncSample:
    t0_ns: int
    t1_ns: int
    t2_ns: int
    t3_ns: int

    @property
    def offset_ns(self) -> float:
        return ((self.t1_ns - self.t0_ns) + (self.t2_ns - self.t3_ns)) / 2.0

    @property
    def rtt_ns(self) -> float:
        return (self.t3_ns - self.t0_ns) - (self.t2_ns - self.t1_ns)


class TimeSync:
    def __init__(self, keep: int = 8) -> None:
        self._samples: deque[SyncSample] = deque(maxlen=keep)

    def add(self, t0_ns: int, t1_ns: int, t2_ns: int, t3_ns: int) -> SyncSample:
        sample = SyncSample(t0_ns, t1_ns, t2_ns, t3_ns)
        self._samples.append(sample)
        return sample

    def best(self) -> SyncSample | None:
        if not self._samples:
            return None
        return min(self._samples, key=lambda s: s.rtt_ns)

    @property
    def offset_ns(self) -> float | None:
        best = self.best()
        return None if best is None else best.offset_ns

    @property
    def quality_ns(self) -> float | None:
        if len(self._samples) < 2:
            return None
        offsets = [s.offset_ns for s in self._samples]
        return max(offsets) - min(offsets)
