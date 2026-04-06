"""Control modes with safe transitions."""
from __future__ import annotations

from yoke.protocol.messages import BaseCmd
from yoke.session.models import ControlMode


def shared_scale(obstacle_distance: float | None, d_near: float = 0.3, d_far: float = 1.0) -> float:
    if obstacle_distance is None:
        return 1.0
    if obstacle_distance <= d_near:
        return 0.0
    if obstacle_distance >= d_far:
        return 1.0
    return (obstacle_distance - d_near) / (d_far - d_near)


def mode_accepts_velocity(mode: ControlMode) -> bool:
    return mode != ControlMode.SUPERVISORY


def apply_mode_scale(mode: ControlMode, base: BaseCmd, obstacle_distance: float | None) -> BaseCmd:
    if mode == ControlMode.SUPERVISORY:
        return BaseCmd()
    if mode == ControlMode.SHARED:
        s = shared_scale(obstacle_distance)
        return BaseCmd(vx=base.vx * s, wz=base.wz * s)
    return base


def can_switch_mode(neutral: bool) -> bool:
    return neutral
