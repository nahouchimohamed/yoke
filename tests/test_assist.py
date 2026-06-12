"""Assist routing tests."""
import time

from yoke.assist.queue import AssistQueue
from yoke.operators.models import Operator, OperatorDirectory


def test_offer_timeout_and_escalation():
    directory = OperatorDirectory()
    directory.put(Operator(id="op1", site="site-a", status="available", skills={"amr": 2}))
    directory.put(Operator(id="op2", site="site-a", status="available", skills={"amr": 1}))
    q = AssistQueue(offer_timeout_s=1.0, sla_s=2.0)
    req = q.add("r1", "site-a", "amr", "grasp_failed", 3)
    now = time.time()
    offered = q.offer_next(directory, now)
    assert offered and offered.offered_to == "op1"
    events = q.tick(now + 1.1)
    assert any(e["type"] == "assist_offer_timeout" for e in events)
    events = q.tick(now + 2.1)
    assert any(e["type"] == "assist_escalated" for e in events)
