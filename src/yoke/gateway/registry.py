"""In-memory robot and connection registry."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from yoke.protocol.messages import Capabilities, Hello
from yoke.safety.supervisor import SafetySupervisor


@dataclass
class RobotConn:
    robot_id: str
    site: str
    robot_type: str
    hello: Hello
    capabilities: Capabilities
    codec: str = "json"
    ws: Any = None
    last_telemetry: dict[str, Any] | None = None
    supervisor: SafetySupervisor = field(default_factory=SafetySupervisor)
    obstacle_distance: float | None = None


class Registry:
    def __init__(self) -> None:
        self.robots: dict[str, RobotConn] = {}
        self.operator_ws: dict[str, Any] = {}

    def add_robot(self, hello: Hello, ws: Any, codec: str) -> RobotConn:
        conn = RobotConn(
            robot_id=hello.robot_id,
            site=hello.site,
            robot_type=hello.robot_type,
            hello=hello,
            capabilities=hello.capabilities,
            codec=codec,
            ws=ws,
        )
        conn.supervisor.workspace = hello.workspace_box
        conn.supervisor.keepouts = list(hello.keepout_boxes)
        self.robots[hello.robot_id] = conn
        return conn

    def remove_robot(self, robot_id: str) -> None:
        self.robots.pop(robot_id, None)
