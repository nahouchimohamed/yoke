"""Single supervisor combining watchdog, governor, fixtures and e-stop."""
from __future__ import annotations

from dataclasses import dataclass

from yoke.config import SafetySettings
from yoke.protocol.messages import ArmCmd, BaseCmd, Box
from yoke.safety.estop import Estop
from yoke.safety.fixtures import project_arm
from yoke.safety.governor import GovernorConfig, LatencyGovernor
from yoke.safety.limits import LimitConfig, clamp_arm, clamp_base
from yoke.safety.shaper import CommandShaper, ShaperConfig
from yoke.safety.watchdog import DeadmanWatchdog, WatchdogConfig, WatchState


@dataclass
class ShapedCommand:
    base: BaseCmd
    arm: ArmCmd
    speed_scale: float
    state: str
    reason: str


class SafetySupervisor:
    def __init__(self, settings: SafetySettings | None = None) -> None:
        s = settings or SafetySettings()
        self.settings = s
        self.limits = LimitConfig(s.max_vx, s.max_wz, s.max_arm_speed)
        self.shaper = CommandShaper(
            ShaperConfig(s.max_accel, s.max_angular_accel, s.max_arm_accel, 1.0 / s.control_hz)
        )
        self.watchdog = DeadmanWatchdog(
            WatchdogConfig(s.hb_timeout_ms, s.cmd_stale_ms, s.resume_neutral_ticks, s.resume_hb_fresh_ms)
        )
        self.governor = LatencyGovernor(
            GovernorConfig(s.governor_rtt_full_ms, s.governor_rtt_min_ms, s.governor_min_scale, s.governor_hold_ms)
        )
        self.estop = Estop()
        self.workspace: Box | None = None
        self.keepouts: list[Box] = []
        self.arm_pos = (0.0, 0.0, 0.0)
        self._last_base = BaseCmd()
        self._last_arm = ArmCmd()

    def on_hb(self, now_ns: int) -> None:
        self.watchdog.on_hb(now_ns)

    def on_cmd(self, now_ns: int, base: BaseCmd, arm: ArmCmd) -> None:
        neutral = base.vx == 0 and base.wz == 0 and all(
            getattr(arm, a) == 0 for a in ("vx", "vy", "vz", "wz")
        )
        self.watchdog.on_cmd(now_ns, neutral)
        self._last_base = base
        self._last_arm = arm

    def request_resume(self) -> None:
        self.watchdog.request_resume()

    def trigger_estop(self, reason: str = "operator") -> None:
        self.estop.trigger(reason)
        self.watchdog.trip("estop")

    def reset_estop(self, supervisor: bool) -> bool:
        ok = self.estop.reset(supervisor)
        if ok:
            self.watchdog.trip("estop_cleared_hold")
        return ok

    def step(self, now_ns: int, rtt_p95_ms: float | None = None) -> ShapedCommand:
        self.watchdog.tick(now_ns)
        scale = self.governor.update(rtt_p95_ms, now_ns)

        if self.estop.latched or self.watchdog.state == WatchState.HELD or self.governor.holding:
            self.shaper.step(BaseCmd(), ArmCmd())
            reason = self.estop.reason or self.watchdog.reason or "latency_hold"
            state = "estop" if self.estop.latched else "held"
            return ShapedCommand(BaseCmd(), ArmCmd(), 0.0, state, reason)

        base = clamp_base(self._last_base, self.limits)
        arm = clamp_arm(self._last_arm, self.limits)
        arm = project_arm(self.arm_pos, arm, self.workspace, self.keepouts, self.settings.fixture_horizon_s)
        base = BaseCmd(vx=base.vx * scale, wz=base.wz * scale)
        arm = ArmCmd(vx=arm.vx * scale, vy=arm.vy * scale, vz=arm.vz * scale, wz=arm.wz * scale)
        out_b, out_a = self.shaper.step(base, arm)
        return ShapedCommand(out_b, out_a, scale, "ok", "")
