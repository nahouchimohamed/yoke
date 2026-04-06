"""Supervisory goals and robot proposals."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PendingProposal:
    id: str
    robot_id: str
    kind: str
    details: dict[str, Any]
    expires_at_ns: int
    resolved: bool = False
    decision: str | None = None


@dataclass
class SupervisoryState:
    goal: tuple[float, float, float] | None = None
    proposals: dict[str, PendingProposal] = field(default_factory=dict)

    def set_goal(self, x: float, y: float, theta: float) -> None:
        self.goal = (x, y, theta)

    def add_proposal(self, p: PendingProposal) -> None:
        self.proposals[p.id] = p

    def respond(self, pid: str, decision: str, now_ns: int) -> PendingProposal | None:
        p = self.proposals.get(pid)
        if not p or p.resolved:
            return None
        if now_ns > p.expires_at_ns:
            p.resolved = True
            p.decision = "reject"
            return p
        p.resolved = True
        p.decision = decision
        return p

    def expire(self, now_ns: int) -> list[PendingProposal]:
        out: list[PendingProposal] = []
        for p in self.proposals.values():
            if not p.resolved and now_ns > p.expires_at_ns:
                p.resolved = True
                p.decision = "reject"
                out.append(p)
        return out
