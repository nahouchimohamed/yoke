"""Slew-rate limiter and low-pass command shaper."""
from __future__ import annotations

from dataclasses import dataclass

from yoke.protocol.messages import ArmCmd, BaseCmd


@dataclass
class ShaperConfig:
    max_accel: float = 2.0
    max_angular_accel: float = 3.0
    max_arm_accel: float = 1.0
    dt_s: float = 0.02


class CommandShaper:
    def __init__(self, cfg: ShaperConfig | None = None) -> None:
        self.cfg = cfg or ShaperConfig()
        self._base = BaseCmd()
        self._arm = ArmCmd()

    @property
    def base(self) -> BaseCmd:
        return self._base

    @property
    def arm(self) -> ArmCmd:
        return self._arm

    def reset(self) -> None:
        self._base = BaseCmd()
        self._arm = ArmCmd()

    def _slew(self, cur: float, target: float, max_delta: float) -> float:
        d = target - cur
        if d > max_delta:
            return cur + max_delta
        if d < -max_delta:
            return cur - max_delta
        return target

    def step(self, base: BaseCmd, arm: ArmCmd | None = None) -> tuple[BaseCmd, ArmCmd]:
        dt = self.cfg.dt_s
        self._base = BaseCmd(
            vx=self._slew(self._base.vx, base.vx, self.cfg.max_accel * dt),
            wz=self._slew(self._base.wz, base.wz, self.cfg.max_angular_accel * dt),
        )
        a = arm or ArmCmd()
        lim = self.cfg.max_arm_accel * dt
        self._arm = ArmCmd(
            vx=self._slew(self._arm.vx, a.vx, lim),
            vy=self._slew(self._arm.vy, a.vy, lim),
            vz=self._slew(self._arm.vz, a.vz, lim),
            wz=self._slew(self._arm.wz, a.wz, lim),
        )
        return self._base, self._arm
