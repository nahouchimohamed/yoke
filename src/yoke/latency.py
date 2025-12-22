"""RTT tracker with EWMA and sliding-window percentiles."""
from __future__ import annotations

from collections import deque


class RttTracker:
    def __init__(self, window: int = 64, alpha: float = 0.2) -> None:
        self._samples: deque[float] = deque(maxlen=window)
        self._ewma: float | None = None
        self._alpha = alpha

    def observe(self, rtt_ms: float) -> None:
        if rtt_ms < 0:
            return
        self._samples.append(float(rtt_ms))
        if self._ewma is None:
            self._ewma = float(rtt_ms)
        else:
            self._ewma = self._alpha * rtt_ms + (1 - self._alpha) * self._ewma

    @property
    def ewma(self) -> float | None:
        return self._ewma

    def percentile(self, p: float) -> float | None:
        if not self._samples:
            return None
        vals = sorted(self._samples)
        if p <= 0:
            return vals[0]
        if p >= 100:
            return vals[-1]
        k = (len(vals) - 1) * (p / 100.0)
        f = int(k)
        c = min(f + 1, len(vals) - 1)
        if f == c:
            return vals[f]
        return vals[f] + (vals[c] - vals[f]) * (k - f)

    def summary(self) -> dict[str, float | None]:
        return {
            "ewma": self._ewma,
            "p50": self.percentile(50),
            "p95": self.percentile(95),
            "p99": self.percentile(99),
        }
