# ROS 2 robot bridge

Optional package `ros2/yoke_ros2` adapts a ROS 2 robot into the Yoke gateway.
The core Python gateway does **not** depend on ROS 2.

## What you get

| Piece | Role |
|-------|------|
| `robot_bridge` node | Connects to `/ws/robot`, publishes `cmd_vel`, reads `odom` / `joint_states` |
| `bridge.launch.py` | Starts the bridge with `robot_id`, `site`, `gateway` |

This is enough ROS 2 practice for packaging (`ament_python`), nodes, topics,
launch files, and integrating a non-ROS system with a robot graph.

## Build (Humble)

```bash
source /opt/ros/humble/setup.bash
cd ros2
colcon build --packages-select yoke_ros2
source install/setup.bash
# terminal A: yoke serve
# terminal B:
ros2 launch yoke_ros2 bridge.launch.py gateway:=ws://127.0.0.1:8080/ws/robot
```

Simulation / integration only — not a certified safety stack. Hardware e-stop
remains mandatory on physical robots.
