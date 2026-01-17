"""Latency governor scales speed from link quality."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GovernorConfig:
    rtt_full_ms: float = 120.0
    rtt_min_ms: float = 400.0
    min_scale: float = 0.25
    hold_ms: float = 500.0


class LatencyGovernor:
    def __init__(self, cfg: GovernorConfig | None = None) -> None:
        self.cfg = cfg or GovernorConfig()
        self.scale = 1.0
        self.holding = False
        self._above_since_ns: int | None = None

    def update(self, rtt_p95_ms: float | None, now_ns: int) -> float:
        if rtt_p95_ms is None:
            self.scale = 1.0
            self.holding = False
            self._above_since_ns = None
            return self.scale
        full = self.cfg.rtt_full_ms
        lo = self.cfg.rtt_min_ms
        if rtt_p95_ms <= full:
            self.scale = 1.0
            self.holding = False
            self._above_since_ns = None
        elif rtt_p95_ms >= lo:
            self.scale = self.cfg.min_scale
            if self._above_since_ns is None:
                self._above_since_ns = now_ns
            elif (now_ns - self._above_since_ns) >= self.cfg.hold_ms * 1_000_000:
                self.holding = True
        else:
            t = (rtt_p95_ms - full) / (lo - full)
            self.scale = 1.0 + t * (self.cfg.min_scale - 1.0)
            self.holding = False
            self._above_since_ns = None
        return self.scale
