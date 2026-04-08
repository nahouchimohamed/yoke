"""FastAPI app factory."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from yoke.auth.audit import AuditLog
from yoke.auth.revocation import RevocationList
from yoke.clock import MonotonicClock
from yoke.config import Settings, load_settings
from yoke.gateway.admin import build_admin_router
from yoke.gateway.control_loop import ControlLoop
from yoke.gateway.fanout import Fanout
from yoke.gateway.operator_ws import operator_endpoint
from yoke.gateway.registry import Registry
from yoke.gateway.robot_ws import robot_endpoint
from yoke.logging import setup_logging
from yoke.metrics import Metrics
from yoke.session.leases import LeaseManager


@dataclass
class AppState:
    settings: Settings
    registry: Registry = field(default_factory=Registry)
    leases: LeaseManager = field(default_factory=LeaseManager)
    audit: AuditLog = field(default_factory=AuditLog)
    revocation: RevocationList = field(default_factory=RevocationList)
    fanout: Fanout = field(default_factory=Fanout)
    metrics: Metrics = field(default_factory=Metrics)
    clock: MonotonicClock = field(default_factory=MonotonicClock)
    control: ControlLoop | None = None
    store: object | None = None
    assist: object | None = None
    operators: object | None = None
    recorder: object | None = None


def create_app(settings: Settings | None = None) -> FastAPI:
    setup_logging()
    settings = settings or load_settings()
    state = AppState(settings=settings)
    state.leases = LeaseManager(ttl_s=settings.safety.lease_ttl_s)
    state.control = ControlLoop(state.registry, state.leases, state.clock, settings.safety.control_hz)

    app = FastAPI(title="yoke", version="0.1.0")
    app.state.yoke = state
    app.include_router(build_admin_router(state))

    console_dir = Path(__file__).resolve().parent.parent / "console"
    ops_dir = Path(__file__).resolve().parent.parent / "ops"
    if console_dir.is_dir():
        @app.get("/console")
        def console_page():
            return FileResponse(console_dir / "index.html")

        app.mount("/console/static", StaticFiles(directory=console_dir), name="console-static")
    if ops_dir.is_dir():
        @app.get("/ops")
        def ops_page():
            return FileResponse(ops_dir / "index.html")

        app.mount("/ops/static", StaticFiles(directory=ops_dir), name="ops-static")

    @app.websocket("/ws/robot")
    async def ws_robot(ws: WebSocket):
        await robot_endpoint(ws, state)

    @app.websocket("/ws/operator")
    async def ws_operator(ws: WebSocket):
        await operator_endpoint(ws, state)

    @app.on_event("startup")
    async def _start():
        if state.control:
            state.control.start()

    @app.on_event("shutdown")
    async def _stop():
        # hold robots
        for conn in state.registry.robots.values():
            conn.supervisor.watchdog.trip("shutdown")
        if state.control:
            await state.control.stop()

    return app
