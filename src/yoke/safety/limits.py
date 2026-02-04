"""Velocity and workspace limits with clamping."""
from __future__ import annotations

from dataclasses import dataclass

from yoke.protocol.messages import ArmCmd, BaseCmd, Box


@dataclass
class LimitConfig:
    max_vx: float = 1.0
    max_wz: float = 1.5
    max_arm_speed: float = 0.25


def clamp_base(cmd: BaseCmd, cfg: LimitConfig) -> BaseCmd:
    vx = max(-cfg.max_vx, min(cfg.max_vx, cmd.vx))
    wz = max(-cfg.max_wz, min(cfg.max_wz, cmd.wz))
    return BaseCmd(vx=vx, wz=wz)


def clamp_arm(cmd: ArmCmd, cfg: LimitConfig) -> ArmCmd:
    def c(v: float) -> float:
        return max(-cfg.max_arm_speed, min(cfg.max_arm_speed, v))

    return ArmCmd(vx=c(cmd.vx), vy=c(cmd.vy), vz=c(cmd.vz), wz=c(cmd.wz))


def inside_box(x: float, y: float, z: float, box: Box) -> bool:
    return (
        box.xmin <= x <= box.xmax
        and box.ymin <= y <= box.ymax
        and box.zmin <= z <= box.zmax
    )
