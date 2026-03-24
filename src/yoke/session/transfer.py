"""Lease transfer and supervisor force release."""
from __future__ import annotations

from yoke.session.leases import LeaseManager
from yoke.session.models import Session, SessionState


def transfer_lease(
    leases: LeaseManager,
    robot_id: str,
    from_op: str,
    to_op: str,
    now_ns: int,
) -> Session | None:
    cur = leases.get(robot_id)
    if not cur or cur.operator != from_op:
        return None
    old = leases.session(cur.session_id)
    if old is None:
        return None
    old.state = SessionState.ENDED
    old.ended_at_ns = now_ns
    leases.release(robot_id, from_op)
    new = Session.create(to_op, robot_id, old.site, now_ns, old.mode)
    leases.claim(new, now_ns)
    return new
