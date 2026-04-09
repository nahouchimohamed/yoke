"""Robot websocket with hello and telemetry."""
from __future__ import annotations

import json
import logging

from fastapi import WebSocket, WebSocketDisconnect

from yoke.protocol.codec import get_codec, negotiate_codec
from yoke.protocol.messages import Hello, Telemetry, ToolAck, parse_message
from yoke.gateway.predict import predict_pose

log = logging.getLogger("yoke.robot_ws")


async def robot_endpoint(ws: WebSocket, state) -> None:
    await ws.accept()
    conn = None
    codec = get_codec("json")
    try:
        raw = await ws.receive_text()
        msg = parse_message(json.loads(raw))
        if not isinstance(msg, Hello):
            await ws.close(code=4000)
            return
        name = negotiate_codec(msg.codecs)
        codec = get_codec(name)
        conn = state.registry.add_robot(msg, ws, name)
        await ws.send_text(json.dumps({"v": 1, "type": "welcome", "features": ["telemetry"], "codec": name}))
        while True:
            data = await ws.receive()
            if data.get("type") == "websocket.disconnect":
                break
            if "bytes" in data and data["bytes"] is not None:
                # camera frame relay
                state.fanout.publish(state.clock.now_ns() / 1e9, {"kind": "frame", "robot_id": conn.robot_id, "data": data["bytes"]})
                continue
            text = data.get("text")
            if not text:
                continue
            m = codec.decode(text.encode("utf-8") if isinstance(text, str) else text)
            if isinstance(m, Telemetry):
                horizon = 0.05
                pred = predict_pose(m.pose, m.vx, m.wz, horizon)
                payload = m.model_dump(mode="json")
                payload["predicted_pose"] = pred.model_dump()
                conn.last_telemetry = payload
                conn.obstacle_distance = m.obstacle_distance
                if m.arm_xyz:
                    conn.supervisor.arm_pos = tuple(m.arm_xyz)
                state.fanout.publish(state.clock.now_ns() / 1e9, {"kind": "telemetry", "robot_id": conn.robot_id, "msg": payload})
            elif isinstance(m, ToolAck):
                tq = state.control.tool_queues.get(conn.robot_id) if state.control else None
                if tq:
                    tq.ack(m.action_seq, m.ok)
    except WebSocketDisconnect:
        pass
    except Exception:
        log.exception("robot ws error")
    finally:
        if conn:
            state.registry.remove_robot(conn.robot_id)
