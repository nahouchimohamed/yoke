"""Robot control lease with TTL renewal."""
from __future__ import annotations

from dataclasses import dataclass

from yoke.session.models import Session


@dataclass
class Lease:
    robot_id: str
    session_id: str
    operator: str
    expires_at_ns: int


class LeaseManager:
    def __init__(self, ttl_s: float = 2.0) -> None:
        self.ttl_ns = int(ttl_s * 1e9)
        self._by_robot: dict[str, Lease] = {}
        self._sessions: dict[str, Session] = {}
        self._spectators: dict[str, set[str]] = {}

    def get(self, robot_id: str) -> Lease | None:
        return self._by_robot.get(robot_id)

    def session(self, session_id: str) -> Session | None:
        return self._sessions.get(session_id)

    def claim(self, session: Session, now_ns: int) -> Lease | None:
        existing = self._by_robot.get(session.robot_id)
        if existing and existing.expires_at_ns > now_ns and existing.operator != session.operator:
            return None
        lease = Lease(
            robot_id=session.robot_id,
            session_id=session.session_id,
            operator=session.operator,
            expires_at_ns=now_ns + self.ttl_ns,
        )
        self._by_robot[session.robot_id] = lease
        self._sessions[session.session_id] = session
        return lease

    def renew(self, robot_id: str, operator: str, now_ns: int) -> bool:
        lease = self._by_robot.get(robot_id)
        if not lease or lease.operator != operator:
            return False
        if lease.expires_at_ns < now_ns:
            return False
        lease.expires_at_ns = now_ns + self.ttl_ns
        return True

    def release(self, robot_id: str, operator: str | None = None) -> Session | None:
        lease = self._by_robot.get(robot_id)
        if not lease:
            return None
        if operator is not None and lease.operator != operator:
            return None
        self._by_robot.pop(robot_id, None)
        return self._sessions.pop(lease.session_id, None)

    def force_release(self, robot_id: str) -> Session | None:
        return self.release(robot_id, operator=None)

    def add_spectator(self, robot_id: str, sub: str) -> None:
        self._spectators.setdefault(robot_id, set()).add(sub)

    def spectators(self, robot_id: str) -> set[str]:
        return set(self._spectators.get(robot_id, set()))

    def expire(self, now_ns: int) -> list[Lease]:
        dead = [l for l in self._by_robot.values() if l.expires_at_ns < now_ns]
        for l in dead:
            self._by_robot.pop(l.robot_id, None)
        return dead
