"""ROS 2 robot bridge: local topics <-> Yoke gateway WebSocket.

This package is optional. The core Yoke gateway does not depend on ROS 2.
Typical graph:

  /cmd_vel (Twist)  <-- bridge <-- shaped cmd from gateway
  /odom (Odometry)  --> bridge --> telemetry to gateway
  /joint_states     --> bridge --> arm_xyz (if present)

Build (ROS 2 Humble, sourced):

  cd ros2 && colcon build --packages-select yoke_ros2
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import threading
from typing import Any

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import JointState


class YokeBridgeNode(Node):
    def __init__(self, robot_id: str, site: str) -> None:
        super().__init__("yoke_robot_bridge")
        self.robot_id = robot_id
        self.site = site
        self._pose = {"x": 0.0, "y": 0.0, "theta": 0.0}
        self._vx = 0.0
        self._wz = 0.0
        self._arm = (0.0, 0.0, 0.0)
        self._cmd_pub = self.create_publisher(Twist, "cmd_vel", 10)
        self.create_subscription(Odometry, "odom", self._on_odom, 10)
        self.create_subscription(JointState, "joint_states", self._on_joints, 10)
        self.get_logger().info(f"bridge ready for robot_id={robot_id}")

    def _on_odom(self, msg: Odometry) -> None:
        self._pose["x"] = msg.pose.pose.position.x
        self._pose["y"] = msg.pose.pose.position.y
        q = msg.pose.pose.orientation
        # yaw from quaternion
        siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
        self._pose["theta"] = math.atan2(siny_cosp, cosy_cosp)
        self._vx = msg.twist.twist.linear.x
        self._wz = msg.twist.twist.angular.z

    def _on_joints(self, msg: JointState) -> None:
        if len(msg.position) >= 3:
            self._arm = (float(msg.position[0]), float(msg.position[1]), float(msg.position[2]))

    def apply_cmd(self, base: dict[str, Any]) -> None:
        tw = Twist()
        tw.linear.x = float(base.get("vx", 0.0))
        tw.angular.z = float(base.get("wz", 0.0))
        self._cmd_pub.publish(tw)

    def telemetry_dict(self, t_ns: int) -> dict[str, Any]:
        return {
            "v": 1,
            "type": "telemetry",
            "t_ns": t_ns,
            "pose": dict(self._pose),
            "vx": self._vx,
            "wz": self._wz,
            "arm_xyz": list(self._arm),
            "obstacle_distance": None,
        }


async def bridge_loop(node: YokeBridgeNode, gateway_url: str) -> None:
    import websockets

    hello = {
        "v": 1,
        "type": "hello",
        "robot_id": node.robot_id,
        "robot_type": "ros2_amr",
        "site": node.site,
        "capabilities": {"base": True, "arm": True, "cameras": [], "tools": [], "max_speed": 1.0},
        "codecs": ["json"],
    }
    async with websockets.connect(gateway_url) as ws:
        await ws.send(json.dumps(hello))
        await ws.recv()
        t = 0
        while rclpy.ok():
            await ws.send(json.dumps(node.telemetry_dict(t)))
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=0.05)
                msg = json.loads(raw)
                if msg.get("type") == "cmd":
                    node.apply_cmd(msg.get("base", {}))
                elif msg.get("type") in {"hold", "estop"}:
                    node.apply_cmd({"vx": 0.0, "wz": 0.0})
            except TimeoutError:
                pass
            t += 50_000_000


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--robot-id", default="ros2-r1")
    parser.add_argument("--site", default="site-a")
    parser.add_argument("--gateway", default="ws://127.0.0.1:8080/ws/robot")
    args, ros_args = parser.parse_known_args(argv)

    rclpy.init(args=ros_args)
    node = YokeBridgeNode(args.robot_id, args.site)

    def spin() -> None:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.05)

    thr = threading.Thread(target=spin, daemon=True)
    thr.start()
    try:
        asyncio.run(bridge_loop(node, args.gateway))
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
