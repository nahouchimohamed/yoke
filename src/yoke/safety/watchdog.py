"""Deadman watchdog with hold and neutral-input resume."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class WatchState(str, Enum):
    OK = "ok"
    HELD = "held"


@dataclass
class WatchdogConfig:
    hb_timeout_ms: int = 300
    cmd_stale_ms: int = 200
    resume_neutral_ticks: int = 3
    resume_hb_fresh_ms: int = 100


class DeadmanWatchdog:
    def __init__(self, cfg: WatchdogConfig | None = None) -> None:
        self.cfg = cfg or WatchdogConfig()
        self.state = WatchState.OK
        self.reason = ""
        self._last_hb_ns: int | None = None
        self._last_cmd_ns: int | None = None
        self._neutral_streak = 0
        self._resume_armed = False

    def on_hb(self, now_ns: int) -> None:
        self._last_hb_ns = now_ns

    def on_cmd(self, now_ns: int, neutral: bool) -> None:
        self._last_cmd_ns = now_ns
        if self.state == WatchState.HELD and self._resume_armed:
            if neutral:
                self._neutral_streak += 1
            else:
                self._neutral_streak = 0

    def request_resume(self) -> None:
        if self.state == WatchState.HELD:
            self._resume_armed = True
            self._neutral_streak = 0

    def trip(self, reason: str) -> None:
        self.state = WatchState.HELD
        self.reason = reason
        self._resume_armed = False
        self._neutral_streak = 0

    def tick(self, now_ns: int) -> WatchState:
        if self.state == WatchState.OK:
            if self._last_hb_ns is None or (now_ns - self._last_hb_ns) > self.cfg.hb_timeout_ms * 1_000_000:
                self.trip("hb_timeout")
            elif self._last_cmd_ns is not None and (now_ns - self._last_cmd_ns) > self.cfg.cmd_stale_ms * 1_000_000:
                # stale command counts as neutral; do not trip solely on age
                pass
        else:
            hb_ok = (
                self._last_hb_ns is not None
                and (now_ns - self._last_hb_ns) <= self.cfg.resume_hb_fresh_ms * 1_000_000
            )
            if (
                self._resume_armed
                and hb_ok
                and self._neutral_streak >= self.cfg.resume_neutral_ticks
            ):
                self.state = WatchState.OK
                self.reason = ""
                self._resume_armed = False
                self._neutral_streak = 0
        return self.state
