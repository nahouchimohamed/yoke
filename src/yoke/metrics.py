"""Prometheus-style in-process metrics registry."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class Metrics:
    counters: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    gauges: dict[str, float] = field(default_factory=dict)
    rtt_ms: list[float] = field(default_factory=list)
    loop_jitter_ns: list[float] = field(default_factory=list)
    cmd_age_ms: list[float] = field(default_factory=list)

    def inc(self, name: str, value: float = 1.0) -> None:
        self.counters[name] += value

    def set_gauge(self, name: str, value: float) -> None:
        self.gauges[name] = value

    def observe_rtt(self, ms: float) -> None:
        self.rtt_ms.append(ms)
        if len(self.rtt_ms) > 2048:
            self.rtt_ms = self.rtt_ms[-1024:]

    def observe_jitter(self, ns: float) -> None:
        self.loop_jitter_ns.append(ns)

    def render(self) -> str:
        lines = []
        for k, v in self.counters.items():
            lines.append(f"# TYPE {k} counter")
            lines.append(f"{k} {v}")
        for k, v in self.gauges.items():
            lines.append(f"# TYPE {k} gauge")
            lines.append(f"{k} {v}")
        return "\n".join(lines) + "\n"
