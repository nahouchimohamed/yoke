"""Operator presence, skills, shifts and stats."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo


@dataclass
class Operator:
    id: str
    site: str
    status: str = "offline"  # offline|available|busy|break
    skills: dict[str, int] = field(default_factory=dict)  # robot_type -> 0-3
    shifts: list[tuple[int, str, str]] = field(default_factory=list)  # weekday, HH:MM, HH:MM
    timezone: str = "UTC"
    assists_last_hour: int = 0
    active_sessions: int = 0
    accept_ms: list[float] = field(default_factory=list)
    resolve_ms: list[float] = field(default_factory=list)

    def on_shift(self, now: datetime | None = None) -> bool:
        now = now or datetime.now(ZoneInfo(self.timezone))
        if now.tzinfo is None:
            now = now.replace(tzinfo=ZoneInfo(self.timezone))
        else:
            now = now.astimezone(ZoneInfo(self.timezone))
        wd = now.weekday()
        hm = now.strftime("%H:%M")
        for day, start, end in self.shifts:
            if day == wd and start <= hm <= end:
                return True
        return not self.shifts  # empty shifts => always on for tests


class OperatorDirectory:
    def __init__(self) -> None:
        self._ops: dict[str, Operator] = {}

    def put(self, op: Operator) -> None:
        self._ops[op.id] = op

    def get(self, oid: str) -> Operator | None:
        return self._ops.get(oid)

    def list(self) -> list[Operator]:
        return list(self._ops.values())

    def available(self) -> list[Operator]:
        return [o for o in self._ops.values() if o.status == "available" and o.on_shift()]
