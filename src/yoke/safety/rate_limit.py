"""Token-bucket rate limiter for operator messages."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class BucketConfig:
    rate: float
    burst: float


class TokenBucket:
    def __init__(self, cfg: BucketConfig) -> None:
        self.rate = cfg.rate
        self.burst = cfg.burst
        self.tokens = cfg.burst
        self._last_ns: int | None = None

    def allow(self, now_ns: int, cost: float = 1.0) -> bool:
        if self._last_ns is None:
            self._last_ns = now_ns
        else:
            dt = (now_ns - self._last_ns) / 1e9
            self.tokens = min(self.burst, self.tokens + dt * self.rate)
            self._last_ns = now_ns
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False


class ConnectionRateLimiter:
    def __init__(
        self,
        cmd: BucketConfig | None = None,
        other: BucketConfig | None = None,
        violation_s: float = 5.0,
    ) -> None:
        self.cmd = TokenBucket(cmd or BucketConfig(100.0, 150.0))
        self.other = TokenBucket(other or BucketConfig(20.0, 40.0))
        self.violation_s = violation_s
        self._deny_since_ns: int | None = None
        self.drops = 0

    def check(self, now_ns: int, is_cmd: bool) -> bool:
        ok = self.cmd.allow(now_ns) if is_cmd else self.other.allow(now_ns)
        if ok:
            self._deny_since_ns = None
            return True
        self.drops += 1
        if self._deny_since_ns is None:
            self._deny_since_ns = now_ns
        return False

    def should_close(self, now_ns: int) -> bool:
        if self._deny_since_ns is None:
            return False
        return (now_ns - self._deny_since_ns) >= self.violation_s * 1e9
