# Yoke

Remote-operation gateway for warehouse robots. Operators claim a robot, stream
control commands, and receive telemetry and low-rate camera frames. The gateway
enforces safety limits, arbitrates control leases, and keeps an audit trail.

Simulation and software safety only — a hardware e-stop is still required on any
physical robot.


## Install

```bash
pip install -e ".[dev]"
yoke serve
yoke token --sub alice --roles operator --sites site-a
```

Open `/console`. Software safety supplements a hardware e-stop; frame relay is
not a production video path.

## ROS 2

Optional robot bridge under `ros2/yoke_ros2` — see [docs/ros2.md](docs/ros2.md).

## Load test

```bash
yoke loadtest --robots 50 --operators 50 --duration 30 --profile lte
```
