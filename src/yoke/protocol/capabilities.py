"""Capability negotiation helpers."""
from __future__ import annotations

from yoke.protocol.messages import Capabilities, Cmd, Denied


def deny_unsupported(cmd: Cmd, caps: Capabilities) -> Denied | None:
    if not caps.base and (cmd.base.vx != 0.0 or cmd.base.wz != 0.0):
        return Denied(reason="base_not_supported")
    if not caps.arm and any(
        getattr(cmd.arm, a) != 0.0 for a in ("vx", "vy", "vz", "wz")
    ):
        return Denied(reason="arm_not_supported")
    if cmd.tool is not None and cmd.tool.action not in caps.tools:
        return Denied(reason="tool_not_supported")
    speed = (cmd.base.vx**2) ** 0.5
    if speed > caps.max_speed + 1e-9:
        return Denied(reason="over_max_speed")
    return None
