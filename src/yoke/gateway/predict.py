"""Dead reckoning pose prediction for operator overlays."""
from __future__ import annotations

import math

from yoke.protocol.messages import Pose


def predict_pose(pose: Pose, vx: float, wz: float, horizon_s: float) -> Pose:
    """Unicycle model advance."""
    if abs(wz) < 1e-9:
        return Pose(
            x=pose.x + vx * horizon_s * math.cos(pose.theta),
            y=pose.y + vx * horizon_s * math.sin(pose.theta),
            theta=pose.theta,
        )
    r = vx / wz
    dtheta = wz * horizon_s
    return Pose(
        x=pose.x + r * (math.sin(pose.theta + dtheta) - math.sin(pose.theta)),
        y=pose.y - r * (math.cos(pose.theta + dtheta) - math.cos(pose.theta)),
        theta=pose.theta + dtheta,
    )
