"""Assist priority queue, scoring, dispatch and escalation."""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from yoke.operators.models import Operator, OperatorDirectory


@dataclass
class AssistRequest:
    id: str
    robot_id: str
    site: str
    robot_type: str
    reason: str
    priority: int
    context: dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    offered_to: str | None = None
    offer_expires: float | None = None
    accepted_by: str | None = None
    resolved: bool = False
    escalated: bool = False
    critical: bool = False


def score_operator(op: Operator, req: AssistRequest) -> float:
    skill = op.skills.get(req.robot_type, 0)
    same_site = 1 if op.site == req.site else 0
    return 3 * skill + 5 * same_site - 2 * op.active_sessions - 0.5 * op.assists_last_hour


class AssistQueue:
    def __init__(self, offer_timeout_s: float = 15.0, sla_s: float = 60.0) -> None:
        self.offer_timeout_s = offer_timeout_s
        self.sla_s = sla_s
        self._items: dict[str, AssistRequest] = {}

    def add(self, robot_id: str, site: str, robot_type: str, reason: str, priority: int, context: dict | None = None) -> AssistRequest:
        req = AssistRequest(
            id=str(uuid.uuid4()),
            robot_id=robot_id,
            site=site,
            robot_type=robot_type,
            reason=reason,
            priority=priority,
            context=context or {},
        )
        self._items[req.id] = req
        return req

    def ordered(self) -> list[AssistRequest]:
        open_items = [r for r in self._items.values() if not r.resolved and r.accepted_by is None]
        return sorted(open_items, key=lambda r: (-r.priority, r.created_at))

    def offer_next(self, directory: OperatorDirectory, now: float | None = None) -> AssistRequest | None:
        now = now or time.time()
        for req in self.ordered():
            if req.offered_to and req.offer_expires and now < req.offer_expires:
                continue
            cands = directory.available()
            if not cands:
                return None
            best = max(cands, key=lambda o: (score_operator(o, req), o.id))
            req.offered_to = best.id
            req.offer_expires = now + self.offer_timeout_s
            return req
        return None

    def accept(self, request_id: str, operator_id: str) -> AssistRequest | None:
        req = self._items.get(request_id)
        if not req or req.resolved:
            return None
        req.accepted_by = operator_id
        req.offered_to = operator_id
        return req

    def resolve(self, request_id: str) -> AssistRequest | None:
        req = self._items.get(request_id)
        if not req:
            return None
        req.resolved = True
        return req

    def tick(self, now: float | None = None) -> list[dict]:
        now = now or time.time()
        events: list[dict] = []
        for req in self._items.values():
            if req.resolved or req.accepted_by:
                continue
            age = now - req.created_at
            if age >= 2 * self.sla_s and not req.critical:
                req.critical = True
                events.append({"type": "assist_critical", "id": req.id})
            elif age >= self.sla_s and not req.escalated:
                req.escalated = True
                req.priority = min(5, req.priority + 1)
                events.append({"type": "assist_escalated", "id": req.id})
            if req.offer_expires and now >= req.offer_expires and req.accepted_by is None:
                req.offered_to = None
                req.offer_expires = None
                events.append({"type": "assist_offer_timeout", "id": req.id})
        return events

    def list(self) -> list[AssistRequest]:
        return list(self._items.values())
