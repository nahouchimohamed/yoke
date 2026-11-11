"""In-process load generator with network profiles."""
from __future__ import annotations

import json
import statistics
from dataclasses import dataclass

from yoke.clock import FakeClock
from yoke.netsim import ImpairedLink
from yoke.safety.supervisor import SafetySupervisor
from yoke.protocol.messages import BaseCmd, ArmCmd
from yoke.sim.operator_agent import OperatorAgent
from yoke.sim.robot_agent import RobotAgent

PROFILES = {
    "wifi": {"delay_ms": 10, "jitter_ms": 5, "loss": 0.0, "reorder": 0.0},
    "lte": {"delay_ms": 40, "jitter_ms": 20, "loss": 0.01, "reorder": 0.02},
    "lossy": {"delay_ms": 80, "jitter_ms": 40, "loss": 0.05, "reorder": 0.05},
}


@dataclass
class LoadResult:
    robots: int
    operators: int
    duration_s: float
    profile: str
    command_loss: float
    jitter_p50_ns: float
    jitter_p95_ns: float
    jitter_p99_ns: float
    hold_counts: int

    def as_dict(self) -> dict:
        return self.__dict__.copy()


def run_loadtest(
    robots: int = 10,
    operators: int = 10,
    duration_s: float = 5.0,
    profile: str = "lte",
) -> LoadResult:
    cfg = PROFILES[profile]
    clock = FakeClock()
    period_ns = 20_000_000
    steps = int(duration_s / 0.02)
    agents = [RobotAgent() for _ in range(robots)]
    ops = [OperatorAgent(vx=0.2) for _ in range(operators)]
    links = [
        ImpairedLink(clock, seed=i, **cfg) for i in range(operators)
    ]
    supers = [SafetySupervisor() for _ in range(robots)]
    sent = 0
    applied = 0
    jitters: list[float] = []
    holds = 0
    for step in range(steps):
        now = clock.now_ns()
        deadline = now
        for i, op in enumerate(ops[:robots]):
            cmd = op.command(now)
            links[i].send(cmd)
            sent += 1
            supers[i].on_hb(now)
        for i, link in enumerate(links[:robots]):
            for msg in link.recv_ready():
                supers[i].on_cmd(now, msg.base, msg.arm)
                applied += 1
            shaped = supers[i].step(now, rtt_p95_ms=cfg["delay_ms"] + cfg["jitter_ms"])
            agents[i].set_cmd(shaped.base, shaped.arm)
            agents[i].step(0.02, now)
            if shaped.state != "ok":
                holds += 1
        clock.advance(period_ns)
        jitters.append(float(clock.now_ns() - (deadline + period_ns)))
    def pct(vals, p):
        if not vals:
            return 0.0
        vals = sorted(vals)
        k = int(round((p / 100) * (len(vals) - 1)))
        return vals[k]

    loss = 0.0 if sent == 0 else max(0.0, 1.0 - applied / sent)
    return LoadResult(
        robots=robots,
        operators=operators,
        duration_s=duration_s,
        profile=profile,
        command_loss=loss,
        jitter_p50_ns=pct(jitters, 50),
        jitter_p95_ns=pct(jitters, 95),
        jitter_p99_ns=pct(jitters, 99),
        hold_counts=holds,
    )


def main_json(**kwargs) -> str:
    return json.dumps(run_loadtest(**kwargs).as_dict(), indent=2)
