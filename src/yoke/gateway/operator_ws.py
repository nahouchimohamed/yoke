"""Operator websocket with claim and heartbeat."""
from __future__ import annotations

import json
import logging
import time

from fastapi import WebSocket, WebSocketDisconnect

from yoke.auth.scopes import can_control
from yoke.auth.tokens import TokenError, verify_token
from yoke.protocol.codec import JsonCodec
from yoke.protocol.messages import (
    Claim,
    Cmd,
    Estop,
    Hb,
    Ping,
    Release,
    Resume,
    ModeMsg,
    Goal,
    parse_message,
)
from yoke.protocol.capabilities import deny_unsupported
from yoke.safety.rate_limit import ConnectionRateLimiter
from yoke.session.models import ControlMode, Session

log = logging.getLogger("yoke.operator_ws")


async def operator_endpoint(ws: WebSocket, state) -> None:
    await ws.accept()
    token = ws.query_params.get("token", "")
    try:
        claims = verify_token(token, state.settings.auth.jwt_secret, state.settings.auth.jwt_alg)
    except TokenError:
        await ws.close(code=4401)
        return
    jti = claims.get("jti", "")
    if state.revocation.is_revoked(jti):
        await ws.close(code=4401)
        return
    sub = claims["sub"]
    scopes = claims.get("scopes", [])
    codec = JsonCodec()
    limiter = ConnectionRateLimiter()
    session = None
    robot_id = None
    await ws.send_text(json.dumps({"v": 1, "type": "welcome", "features": ["control"], "codec": "json"}))
    q = state.fanout.subscribe(f"op:{sub}:{id(ws)}")
    try:
        while True:
            # drain fanout non-blocking via wait with timeout
            import asyncio

            recv_task = asyncio.create_task(ws.receive_text())
            fan_task = asyncio.create_task(q.get())
            done, pending = await asyncio.wait({recv_task, fan_task}, return_when=asyncio.FIRST_COMPLETED)
            for t in pending:
                t.cancel()
            if fan_task in done:
                item = fan_task.result()
                if item.get("kind") == "telemetry" and (robot_id is None or item["robot_id"] == robot_id):
                    await ws.send_text(json.dumps({"v": 1, "type": "telemetry", **item["msg"]}))
                continue
            text = recv_task.result()
            now_ns = state.clock.now_ns()
            msg = parse_message(json.loads(text))
            is_cmd = isinstance(msg, Cmd)
            if not limiter.check(now_ns, is_cmd):
                if session:
                    session.dropped_rate += 1
                if limiter.should_close(now_ns):
                    await ws.close(code=4003, reason="policy_violation")
                    return
                continue
            if isinstance(msg, Claim):
                if not can_control(scopes, msg.robot_id):
                    await ws.send_text(json.dumps({"v": 1, "type": "denied", "reason": "forbidden"}))
                    continue
                if msg.robot_id not in state.registry.robots:
                    await ws.send_text(json.dumps({"v": 1, "type": "denied", "reason": "robot_offline"}))
                    continue
                session = Session.create(sub, msg.robot_id, state.registry.robots[msg.robot_id].site, now_ns, ControlMode(msg.mode))
                lease = state.leases.claim(session, now_ns)
                if lease is None:
                    await ws.send_text(json.dumps({"v": 1, "type": "denied", "reason": "busy"}))
                    session = None
                    continue
                robot_id = msg.robot_id
                state.audit.append(sub, "claim", msg.robot_id, {"session_id": session.session_id})
                await ws.send_text(
                    json.dumps({"v": 1, "type": "claimed", "session_id": session.session_id, "robot_id": msg.robot_id})
                )
            elif isinstance(msg, Release) and session:
                state.leases.release(session.robot_id, sub)
                state.audit.append(sub, "release", session.robot_id, {})
                session = None
                robot_id = None
            elif isinstance(msg, Hb) and session:
                state.leases.renew(session.robot_id, sub, now_ns)
                conn = state.registry.robots.get(session.robot_id)
                if conn:
                    conn.supervisor.on_hb(now_ns)
            elif isinstance(msg, Cmd) and session:
                conn = state.registry.robots.get(session.robot_id)
                if not conn:
                    continue
                denied = deny_unsupported(msg, conn.capabilities)
                if denied:
                    await ws.send_text(json.dumps(denied.model_dump()))
                    continue
                age_ms = (now_ns - msg.sent_at_ns) / 1e6
                if age_ms > state.settings.safety.cmd_stale_ms:
                    session.dropped_stale += 1
                    conn.supervisor.on_cmd(now_ns, type(msg.base)(), type(msg.arm)())
                else:
                    session.commands += 1
                    conn.supervisor.on_cmd(now_ns, msg.base, msg.arm)
                    if msg.tool and state.control:
                        from yoke.gateway.actions import ToolQueue

                        tq = state.control.tool_queues.setdefault(session.robot_id, ToolQueue())
                        tq.enqueue(msg.tool.action, msg.tool.action_seq, msg.tool.force)
            elif isinstance(msg, Resume) and session:
                conn = state.registry.robots.get(session.robot_id)
                if conn:
                    conn.supervisor.request_resume()
            elif isinstance(msg, Estop) and session:
                conn = state.registry.robots.get(session.robot_id)
                if conn:
                    conn.supervisor.trigger_estop("operator")
                    session.estops += 1
                    state.audit.append(sub, "estop", session.robot_id, {})
            elif isinstance(msg, ModeMsg) and session:
                conn = state.registry.robots.get(session.robot_id)
                if conn:
                    shaped = conn.supervisor.shaper
                    neutral = shaped.base.vx == 0 and shaped.base.wz == 0
                    if neutral:
                        session.mode = ControlMode(msg.mode)
                        state.audit.append(sub, "mode_change", session.robot_id, {"mode": msg.mode})
                        await ws.send_text(json.dumps({"v": 1, "type": "mode_changed", "mode": msg.mode}))
            elif isinstance(msg, Goal) and session:
                # stored on supervisory state if present
                pass
            elif isinstance(msg, Ping):
                t1 = state.clock.now_ns()
                await ws.send_text(
                    json.dumps({"v": 1, "type": "pong", "id": msg.id, "t0_ns": msg.t0_ns, "t1_ns": t1})
                )
                state.metrics.observe_rtt((t1 - msg.t0_ns) / 1e6)
    except WebSocketDisconnect:
        pass
    except Exception:
        log.exception("operator ws error")
    finally:
        state.fanout.unsubscribe(f"op:{sub}:{id(ws)}")
        if session:
            state.leases.release(session.robot_id, sub)
