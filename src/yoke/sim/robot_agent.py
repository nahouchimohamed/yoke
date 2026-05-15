"""Differential-drive base and arm robot agent with actuator lag."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from yoke.protocol.messages import ArmCmd, BaseCmd, Pose


@dataclass
class RobotAgent:
    pose: Pose = field(default_factory=Pose)
    arm: tuple[float, float, float] = (0.3, 0.0, 0.2)
    vx: float = 0.0
    wz: float = 0.0
    cmd_base: BaseCmd = field(default_factory=BaseCmd)
    cmd_arm: ArmCmd = field(default_factory=ArmCmd)
    tau_base: float = 0.15
    tau_arm: float = 0.1
    odom_noise: float = 0.001
    rng: random.Random = field(default_factory=lambda: random.Random(0))
    fault: str | None = None
    fault_until_ns: int = 0

    def set_cmd(self, base: BaseCmd, arm: ArmCmd | None = None) -> None:
        self.cmd_base = base
        if arm:
            self.cmd_arm = arm

    def inject_fault(self, kind: str, until_ns: int) -> None:
        self.fault = kind
        self.fault_until_ns = until_ns

    def step(self, dt_s: float, now_ns: int = 0) -> dict:
        if self.fault and now_ns > self.fault_until_ns:
            self.fault = None
        target_vx = 0.0 if self.fault == "stuck_wheel" else self.cmd_base.vx
        target_wz = 0.0 if self.fault == "stuck_wheel" else self.cmd_base.wz
        a = 1.0 - math.exp(-dt_s / max(self.tau_base, 1e-6))
        self.vx += a * (target_vx - self.vx)
        self.wz += a * (target_wz - self.wz)
        self.pose = Pose(
            x=self.pose.x + self.vx * dt_s * math.cos(self.pose.theta),
            y=self.pose.y + self.vx * dt_s * math.sin(self.pose.theta),
            theta=self.pose.theta + self.wz * dt_s,
        )
        self.pose = Pose(
            x=self.pose.x + self.rng.gauss(0, self.odom_noise),
            y=self.pose.y + self.rng.gauss(0, self.odom_noise),
            theta=self.pose.theta,
        )
        aa = 1.0 - math.exp(-dt_s / max(self.tau_arm, 1e-6))
        ax = self.arm[0] + aa * self.cmd_arm.vx * dt_s * 10
        ay = self.arm[1] + aa * self.cmd_arm.vy * dt_s * 10
        az = self.arm[2] + aa * self.cmd_arm.vz * dt_s * 10
        self.arm = (ax, ay, az)
        drop = self.fault == "sensor_dropout"
        return {
            "pose": self.pose,
            "vx": 0.0 if drop else self.vx,
            "wz": 0.0 if drop else self.wz,
            "arm_xyz": self.arm,
            "obstacle_distance": 2.0,
        }
