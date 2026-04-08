"""REST endpoints for robots, sessions and e-stop."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel


class EstopBody(BaseModel):
    reason: str = "admin"
    reset: bool = False


def build_admin_router(app_state) -> APIRouter:
    router = APIRouter(prefix="/v1")

    @router.get("/health")
    def health():
        return {"ok": True}

    @router.get("/robots")
    def robots():
        return [
            {
                "robot_id": r.robot_id,
                "site": r.site,
                "robot_type": r.robot_type,
                "codec": r.codec,
            }
            for r in app_state.registry.robots.values()
        ]

    @router.get("/sessions")
    def sessions():
        out = []
        for lease in list(app_state.leases._by_robot.values()):
            s = app_state.leases.session(lease.session_id)
            if s:
                out.append(
                    {
                        "session_id": s.session_id,
                        "operator": s.operator,
                        "robot_id": s.robot_id,
                        "state": s.state.value,
                        "mode": s.mode.value,
                    }
                )
        return out

    @router.post("/robots/{robot_id}/estop")
    def estop(robot_id: str, body: EstopBody):
        conn = app_state.registry.robots.get(robot_id)
        if not conn:
            raise HTTPException(404, "robot not found")
        if body.reset:
            ok = conn.supervisor.reset_estop(supervisor=True)
            if not ok:
                raise HTTPException(400, "reset failed")
            app_state.audit.append("admin", "estop_reset", robot_id, {})
            return {"latched": False}
        conn.supervisor.trigger_estop(body.reason)
        app_state.audit.append("admin", "estop", robot_id, {"reason": body.reason})
        return {"latched": True}

    return router
