"""Session models and lifecycle states."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum


class SessionState(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    HELD = "held"
    ENDED = "ended"
    RECOVERED = "recovered"


class ControlMode(str, Enum):
    DIRECT = "direct"
    SHARED = "shared"
    SUPERVISORY = "supervisory"


@dataclass
class Session:
    session_id: str
    operator: str
    robot_id: str
    site: str
    mode: ControlMode = ControlMode.DIRECT
    state: SessionState = SessionState.PENDING
    started_at_ns: int = 0
    ended_at_ns: int | None = None
    spectators: list[str] = field(default_factory=list)
    commands: int = 0
    dropped_stale: int = 0
    dropped_ooo: int = 0
    dropped_rate: int = 0
    estops: int = 0
    mode_time_s: dict[str, float] = field(default_factory=lambda: {"direct": 0.0, "shared": 0.0, "supervisory": 0.0})
    holds: list[dict] = field(default_factory=list)

    @staticmethod
    def create(operator: str, robot_id: str, site: str, now_ns: int, mode: ControlMode = ControlMode.DIRECT) -> Session:
        return Session(
            session_id=str(uuid.uuid4()),
            operator=operator,
            robot_id=robot_id,
            site=site,
            mode=mode,
            state=SessionState.ACTIVE,
            started_at_ns=now_ns,
        )
