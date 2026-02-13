"""Virtual fixtures for arm commands."""
from __future__ import annotations

from yoke.protocol.messages import ArmCmd, Box


def _in_box(p: tuple[float, float, float], box: Box) -> bool:
    x, y, z = p
    return box.xmin <= x <= box.xmax and box.ymin <= y <= box.ymax and box.zmin <= z <= box.zmax


def project_arm(
    pos: tuple[float, float, float],
    cmd: ArmCmd,
    workspace: Box | None,
    keepouts: list[Box],
    horizon_s: float = 0.1,
) -> ArmCmd:
    """Remove inward-normal velocity that would enter keep-outs; clamp to workspace."""
    px, py, pz = pos
    vx, vy, vz = cmd.vx, cmd.vy, cmd.vz
    pred = (px + vx * horizon_s, py + vy * horizon_s, pz + vz * horizon_s)

    for box in keepouts:
        if _in_box(pred, box) and not _in_box(pos, box):
            # crossing into keepout — zero components that move deeper
            cx = (box.xmin + box.xmax) / 2
            cy = (box.ymin + box.ymax) / 2
            cz = (box.zmin + box.zmax) / 2
            nx, ny, nz = px - cx, py - cy, pz - cz
            # if velocity points toward center, kill it
            if nx * vx + ny * vy + nz * vz < 0:
                vx = vy = vz = 0.0
        elif _in_box(pos, box):
            # inside: only allow outward
            cx = (box.xmin + box.xmax) / 2
            cy = (box.ymin + box.ymax) / 2
            cz = (box.zmin + box.zmax) / 2
            nx, ny, nz = px - cx, py - cy, pz - cz
            if nx * vx + ny * vy + nz * vz < 0:
                vx = vy = vz = 0.0

    if workspace is not None:
        nx, ny, nz = pred
        if nx < workspace.xmin or nx > workspace.xmax:
            vx = 0.0
        if ny < workspace.ymin or ny > workspace.ymax:
            vy = 0.0
        if nz < workspace.zmin or nz > workspace.zmax:
            vz = 0.0

    return ArmCmd(vx=vx, vy=vy, vz=vz, wz=cmd.wz)
