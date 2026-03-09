"""Session summary reports."""
from __future__ import annotations

from typing import Any

from yoke.latency import RttTracker
from yoke.session.models import Session, SessionState


def build_report(session: Session, rtt: RttTracker | None = None) -> dict[str, Any]:
    ended = session.ended_at_ns or session.started_at_ns
    duration_s = max(0.0, (ended - session.started_at_ns) / 1e9)
    summary = rtt.summary() if rtt else {"p50": None, "p95": None, "p99": None}
    return {
        "session_id": session.session_id,
        "operator": session.operator,
        "robot": session.robot_id,
        "started_at": session.started_at_ns,
        "ended_at": session.ended_at_ns,
        "duration_s": duration_s,
        "commands": session.commands,
        "dropped": {
            "stale": session.dropped_stale,
            "out_of_order": session.dropped_ooo,
            "rate_limited": session.dropped_rate,
        },
        "rtt": {"p50": summary["p50"], "p95": summary["p95"], "p99": summary["p99"]},
        "holds": session.holds,
        "estops": session.estops,
        "mode_time_s": session.mode_time_s,
        "state": session.state.value if isinstance(session.state, SessionState) else session.state,
    }
