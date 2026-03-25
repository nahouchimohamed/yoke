"""Fixed-rate control loop forwarding shaped commands."""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable

from yoke.clock import Clock, MonotonicClock
from yoke.protocol.codec import get_codec
from yoke.protocol.messages import Cmd, dump_message
from yoke.session.leases import LeaseManager
from yoke.session.modes import apply_mode_scale
from yoke.session.models import ControlMode

log = logging.getLogger("yoke.control")


class ControlLoop:
    def __init__(
        self,
        registry: Any,
        leases: LeaseManager,
        clock: Clock | None = None,
        hz: float = 50.0,
        send: Callable[[Any, dict], Any] | None = None,
    ) -> None:
        self.registry = registry
        self.leases = leases
        self.clock = clock or MonotonicClock()
        self.period_ns = int(1e9 / hz)
        self._send = send
        self._task: asyncio.Task | None = None
        self._running = False
        self.last_jitter_ns = 0
        self._next_deadline_ns: int | None = None
        self.tool_queues: dict[str, Any] = {}

    def step(self, now_ns: int) -> list[dict]:
        out: list[dict] = []
        for robot_id, conn in list(self.registry.robots.items()):
            lease = self.leases.get(robot_id)
            rtt = None
            shaped = conn.supervisor.step(now_ns, rtt)
            mode = ControlMode.DIRECT
            session = self.leases.session(lease.session_id) if lease else None
            if session:
                mode = session.mode
            base = apply_mode_scale(mode, shaped.base, conn.obstacle_distance)
            if shaped.state != "ok":
                base = type(base)()
            msg = {
                "v": 1,
                "type": "cmd",
                "seq": int(now_ns // self.period_ns),
                "sent_at_ns": now_ns,
                "base": {"vx": base.vx, "wz": base.wz},
                "arm": {
                    "vx": shaped.arm.vx,
                    "vy": shaped.arm.vy,
                    "vz": shaped.arm.vz,
                    "wz": shaped.arm.wz,
                },
            }
            out.append({"robot_id": robot_id, "msg": msg, "safety": shaped})
            if self._send and conn.ws is not None:
                self._send(conn, msg)
        return out

    async def _ticker(self) -> None:
        self._next_deadline_ns = self.clock.now_ns()
        while self._running:
            now = self.clock.now_ns()
            if self._next_deadline_ns is None:
                self._next_deadline_ns = now
            self.last_jitter_ns = now - self._next_deadline_ns
            self.step(now)
            self._next_deadline_ns += self.period_ns
            delay = max(0, (self._next_deadline_ns - self.clock.now_ns()) / 1e9)
            await asyncio.sleep(delay)

    def start(self) -> None:
        if self._task:
            return
        self._running = True
        self._task = asyncio.create_task(self._ticker())

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
